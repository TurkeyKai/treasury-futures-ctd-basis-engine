"""CLI entrypoint for Treasury Futures CTD & Basis Engine."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import analyze_futures_basket, sample_ust_10y_basket
from .lm_studio import generate_basis_desk_memo
from .report import render_basis_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ctd-basis", description="Zero-dependency Bond Futures CTD & Basis Engine.")
    parser.add_argument("--futures-price", type=float, default=None)
    parser.add_argument("--repo", type=float, default=0.048)
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--report", default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", default="http://localhost:1234/v1")
    parser.add_argument("--model", default="local-model")
    args = parser.parse_args(argv)

    bonds, default_fut = sample_ust_10y_basket()
    fut_px = default_fut if args.futures_price is None else args.futures_price
    rep = analyze_futures_basket(bonds, futures_price=fut_px, repo_rate=args.repo, days_to_delivery=args.days)
    print(
        f"CTD Basis: CTD={rep.ctd.bond.cusip}, CF={rep.ctd.conversion_factor:.4f}, "
        f"IRR={rep.ctd.implied_repo_rate:.2%}, NetBasis={rep.ctd.net_basis_pts:+.4f}, FutDV01={rep.futures_dv01_per_100:.4f}"
    )
    if args.lm_studio:
        memo = generate_basis_desk_memo(rep, base_url=args.lm_studio_url, model=args.model)
        print(f"\n[{memo.source} | {memo.model}]\n{memo.memo}")
    if args.report:
        render_basis_report_html(rep, args.report)
    return 0
