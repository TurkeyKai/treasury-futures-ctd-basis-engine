"""Warm editorial HTML + inline SVG report for Treasury Futures CTD & Basis Analytics."""

from __future__ import annotations

from pathlib import Path

from .engine import FuturesBasketReport


def render_basis_report_html(report: FuturesBasketReport, output_path: str | Path) -> str:
    """Render a standalone zero-CDN warm HTML/SVG deliverable basket dashboard."""
    w, h = 760, 290
    pad_l, pad_r, pad_t, pad_b = 145, 40, 34, 42
    irrs = [m.implied_repo_rate * 100.0 for m in report.bonds]
    lo = min(min(irrs), report.repo_rate * 100.0) - 0.5
    hi = max(max(irrs), report.repo_rate * 100.0) + 0.5
    span = max(0.5, hi - lo)
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    row_h = plot_h / max(1, len(report.bonds))

    def _x(val: float) -> float:
        return pad_l + ((val - lo) / span) * plot_w

    bars = []
    for i, m in enumerate(report.bonds):
        y = pad_t + i * row_h + 7
        bh = max(16, row_h - 14)
        irr_pct = m.implied_repo_rate * 100.0
        x_end = _x(irr_pct)
        fill = "#c2410c" if m.is_ctd else "#d97706"
        tag = " [CTD]" if m.is_ctd else ""
        bars.append(
            f'<text x="{pad_l - 8}" y="{y + bh * 0.7:.1f}" text-anchor="end" font-size="11" fill="#3d2b1f">{m.bond.cusip}{tag}</text>'
            f'<rect x="{pad_l}" y="{y:.1f}" width="{max(4.0, x_end - pad_l):.1f}" height="{bh:.1f}" rx="4" fill="{fill}" />'
            f'<text x="{x_end + 6:.1f}" y="{y + bh * 0.7:.1f}" font-size="11" font-weight="600" fill="#3d2b1f">{irr_pct:.2f}%</text>'
        )

    repo_x = _x(report.repo_rate * 100.0)
    rows_html = "\n".join(
        f"<tr><td><strong>{m.bond.cusip}{' ★ CTD' if m.is_ctd else ''}</strong></td>"
        f"<td>{m.conversion_factor:.4f}</td><td>{m.bond.clean_price:.2f}</td>"
        f"<td>{m.gross_basis_32nds:+.2f}/32</td><td>{m.net_basis_pts:+.4f}</td>"
        f"<td>{m.implied_repo_rate:.2%}</td><td>{m.dv01_per_100:.4f}</td></tr>"
        for m in report.bonds
    )
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Treasury Futures CTD &amp; Basis Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#3d2b1f;max-width:860px;margin:32px auto;padding:0 20px}}
.card{{background:#fffdf9;border:1px solid #efd8c2;border-radius:14px;padding:22px;margin-bottom:20px}}
h1{{color:#7c2d12;margin:0 0 6px}} .sub{{color:#7c5a44;font-size:14px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}}
.kpi{{background:#fff5ea;border:1px solid #f3d5b5;border-radius:10px;padding:12px}}
.kpi b{{display:block;font-size:19px;color:#9a3412}} .kpi span{{font-size:12px;color:#7c5a44}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th,td{{padding:9px;border-bottom:1px solid #f1dfd0;text-align:right}}
th:first-child,td:first-child{{text-align:left}} th{{color:#7c2d12;background:#fff5ea}}
</style></head><body>
<div class="card">
<h1>Treasury Futures CTD &amp; Basis Analytics</h1>
<div class="sub">Futures Price: {report.futures_price:.3f} · Actual Repo: {report.repo_rate:.2%} · Delivery: {report.days_to_delivery}d · Notional Coupon: {report.notional_coupon:.0%}</div>
<div class="kpis">
  <div class="kpi"><span>Cheapest-to-Deliver</span><b>{report.ctd.bond.cusip}</b></div>
  <div class="kpi"><span>CTD Implied Repo</span><b>{report.ctd.implied_repo_rate:.2%}</b></div>
  <div class="kpi"><span>CTD Net Basis (BNOC)</span><b>{report.ctd.net_basis_pts:+.4f}</b></div>
  <div class="kpi"><span>Futures DV01 / 100</span><b>{report.futures_dv01_per_100:.4f}</b></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Implied Repo Rate by Deliverable Bond">
  <rect x="0" y="0" width="{w}" height="{h}" rx="10" fill="#fffaf3" stroke="#f0d9c2"/>
  <text x="{pad_l}" y="20" font-size="12" font-weight="700" fill="#7c2d12">Implied Repo Rate (%) vs Actual Repo Benchmark ({report.repo_rate:.2%})</text>
  <line x1="{repo_x:.1f}" y1="{pad_t}" x2="{repo_x:.1f}" y2="{h - pad_b}" stroke="#9a3412" stroke-dasharray="5,4" stroke-width="2"/>
  <text x="{repo_x:.1f}" y="{h - 16}" text-anchor="middle" font-size="11" fill="#9a3412">Repo {report.repo_rate:.2%}</text>
  {''.join(bars)}
</svg>
</div>
<div class="card">
<table><thead><tr><th>Deliverable Bond</th><th>CF</th><th>Clean Px</th><th>Gross Basis</th><th>Net Basis</th><th>Implied Repo</th><th>DV01/100</th></tr></thead>
<tbody>{rows_html}</tbody></table>
</div></body></html>"""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return html
