"""Zero-dependency local LM Studio Fixed Income Basis Desk Memo generator."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import FuturesBasketReport


@dataclass(frozen=True)
class BasisDeskMemo:
    """Structured Fixed Income Basis Trading memo from local LM Studio or offline fallback."""

    source: str
    model: str
    memo: str


def _offline_fallback(report: FuturesBasketReport) -> str:
    ctd = report.ctd
    spread_bps = (ctd.implied_repo_rate - report.repo_rate) * 10_000.0
    trade_bias = (
        "LONG BASIS / CASH-AND-CARRY RICH (IRR > Actual Repo)"
        if spread_bps > 5.0
        else "FAIR / SHORT BASIS MONITOR (Delivery Option Priced In)"
    )
    ranked = sorted(report.bonds, key=lambda m: m.implied_repo_rate, reverse=True)
    runner_up = ranked[1] if len(ranked) > 1 else ctd
    irr_gap_bps = (ctd.implied_repo_rate - runner_up.implied_repo_rate) * 10_000.0
    return (
        f"Fixed Income Futures Basis Desk Memo (Deterministic Offline Fallback) — {trade_bias}\n"
        f"- Cheapest-to-Deliver (CTD): {ctd.bond.cusip} (CF={ctd.conversion_factor:.4f}, "
        f"Gross Basis={ctd.gross_basis_32nds:+.2f}/32, Net Basis={ctd.net_basis_pts:+.4f} pts).\n"
        f"- Financing & Arbitrage: Implied Repo={ctd.implied_repo_rate:.2%} vs Actual Repo={report.repo_rate:.2%} "
        f"(spread={spread_bps:+.1f} bps); runner-up {runner_up.bond.cusip} trails by {irr_gap_bps:.1f} bps.\n"
        f"- Duration & Hedging: CTD DV01={ctd.dv01_per_100:.4f}, Implied Futures DV01={report.futures_dv01_per_100:.4f} per 100 face.\n"
        f"- Switch Risk: Yield shifts across the 6% notional threshold can rotate CTD toward longer-duration bonds."
    )


def generate_basis_desk_memo(
    report: FuturesBasketReport,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> BasisDeskMemo:
    """Query local LM Studio for a rates basis-desk brief, falling back offline automatically."""
    url = base_url.rstrip("/") + "/chat/completions"
    ctd = report.ctd
    prompt = (
        "You are a Fixed Income Treasury Futures Basis Desk Strategist. Write a concise 4-bullet desk brief:\n"
        f"Futures Price={report.futures_price:.3f}, Repo={report.repo_rate:.2%}, Days to Delivery={report.days_to_delivery}\n"
        f"CTD={ctd.bond.cusip}, CF={ctd.conversion_factor:.4f}, GrossBasis={ctd.gross_basis_32nds:.2f}/32, "
        f"NetBasis={ctd.net_basis_pts:.4f}, IRR={ctd.implied_repo_rate:.2%}, FuturesDV01={report.futures_dv01_per_100:.4f}"
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a senior Fixed Income Rates & Basis Strategist."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 350,
        }
    ).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"].strip()
        return BasisDeskMemo(source="lm_studio", model=data.get("model", model), memo=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        return BasisDeskMemo(source="offline_fallback", model="deterministic-rates-desk", memo=_offline_fallback(report))
