"""Unit tests for Treasury Futures CTD & Basis Engine."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ctd_basis import (
    DeliverableBond,
    analyze_futures_basket,
    bond_dv01_per_100,
    compute_conversion_factor,
    compute_hedge_ratio,
    generate_basis_desk_memo,
    render_basis_report_html,
    sample_ust_10y_basket,
)
from ctd_basis.cli import main as cli_main


class TestCTDBasis(unittest.TestCase):
    def test_conversion_factor_at_notional_coupon_is_unity(self) -> None:
        cf = compute_conversion_factor(coupon_rate=0.06, years_to_maturity=8.0, notional_coupon=0.06)
        self.assertAlmostEqual(cf, 1.0, places=3)

    def test_lower_coupon_has_lower_conversion_factor(self) -> None:
        cf_low = compute_conversion_factor(0.035, 8.0, 0.06)
        cf_high = compute_conversion_factor(0.055, 8.0, 0.06)
        self.assertLess(cf_low, cf_high)
        self.assertLess(cf_low, 1.0)

    def test_ctd_has_highest_implied_repo_in_basket(self) -> None:
        bonds, fut = sample_ust_10y_basket()
        rep = analyze_futures_basket(bonds, futures_price=fut, repo_rate=0.048, days_to_delivery=90)
        self.assertTrue(rep.ctd.is_ctd)
        self.assertEqual(sum(1 for b in rep.bonds if b.is_ctd), 1)
        self.assertEqual(rep.ctd.implied_repo_rate, max(b.implied_repo_rate for b in rep.bonds))

    def test_higher_futures_price_raises_implied_repo(self) -> None:
        bonds, fut = sample_ust_10y_basket()
        r1 = analyze_futures_basket(bonds, futures_price=fut - 0.5, repo_rate=0.048)
        r2 = analyze_futures_basket(bonds, futures_price=fut + 0.5, repo_rate=0.048)
        self.assertGreater(r2.ctd.implied_repo_rate, r1.ctd.implied_repo_rate)

    def test_hedge_ratio_scales_with_target_dv01(self) -> None:
        dv01_10y = bond_dv01_per_100(0.0425, 10.0, 0.043)
        dv01_ctd = bond_dv01_per_100(0.03875, 6.75, 0.0428)
        hr = compute_hedge_ratio(dv01_10y, dv01_ctd, 0.875)
        self.assertGreater(hr, 1.0)

    def test_invalid_basket_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            analyze_futures_basket([], futures_price=110.0)
        with self.assertRaises(ValueError):
            compute_conversion_factor(0.04, -1.0)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        bonds, fut = sample_ust_10y_basket()
        rep = analyze_futures_basket(bonds, futures_price=fut)
        fake = MagicMock()
        fake.__enter__.return_value = fake
        fake.read.return_value = json.dumps(
            {"model": "qwen2.5-14b", "choices": [{"message": {"content": "Long CTD basis looks attractive."}}]}
        ).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=fake):
            live = generate_basis_desk_memo(rep)
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("CTD basis", live.memo)
        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            off = generate_basis_desk_memo(rep, base_url="http://127.0.0.1:9/v1")
        self.assertEqual(off.source, "offline_fallback")
        self.assertIn("Cheapest-to-Deliver", off.memo)

    def test_warm_svg_report_and_cli_with_lm_studio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ctd.html"
            with patch("urllib.request.urlopen", side_effect=OSError("offline")):
                rc = cli_main(["--lm-studio", "--report", str(out)])
            self.assertEqual(rc, 0)
            html = out.read_text(encoding="utf-8")
            self.assertIn("<svg", html)
            self.assertIn("Implied Repo", html)


if __name__ == "__main__":
    unittest.main()
