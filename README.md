# Treasury Futures CTD, Conversion Factor & Basis Engine

[![CI](https://github.com/TurkeyKai/treasury-futures-ctd-basis-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/treasury-futures-ctd-basis-engine/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Institutional Rates Desk Cash-and-Carry Basis, Conversion Factor, Implied Repo & Local LM Studio Brief (English + 中文详解)**  
> Pure-Python CME/Eurex bond futures analytics engine computing **Conversion Factors (CF)**, **Cheapest-to-Deliver (CTD)** selection, **Gross Basis (in 32nds)**, **Net Basis (BNOC)**, **Implied Repo Rate (IRR)**, **Futures DV01 / Hedge Ratios**, warm editorial SVG reports, and local **LM Studio** desk commentary.  
> 零第三方依赖纯 Python 国债期货基差与最便宜可交割券（CTD）引擎，完整实现转换因子、总基差/净基差（BNOC）、隐含回购利率（IRR）、期货 DV01 对冲比率、暖色调 SVG 报告及本地 LM Studio 利率交易台简报。

---

## Core Formulas | 核心定价公式

$$\text{Gross Basis} = P_{\text{clean}} - F \times \text{CF}, \qquad \text{Net Basis (BNOC)} = \text{Gross Basis} - \text{Carry}$$
$$\text{Implied Repo Rate (IRR)} = \frac{F \times \text{CF} + \text{AI}_{\text{delivery}} - P_{\text{dirty}}}{P_{\text{dirty}}} \times \frac{360}{\text{Days}}, \qquad \text{DV01}_{\text{futures}} \approx \frac{\text{DV01}_{\text{CTD}}}{\text{CF}_{\text{CTD}}}$$

---

## Beginner-Friendly Step-by-Step Guide (EN + 中文详解)

1. **Step 1 — Compute Conversion Factors (`compute_conversion_factor`) (计算转换因子 CF)**  
   Because a Treasury futures contract accepts a basket of bonds with different coupons and maturities, CME discounts each bond at a standard **6% notional yield** to normalize delivery invoice prices.
2. **Step 2 — Rank Deliverable Bonds by Implied Repo (`analyze_futures_basket`) (按隐含回购利率筛选 CTD)**  
   The short futures holder delivers whichever bond maximizes **Implied Repo Rate (IRR)** (equivalently minimizes **Net Basis**). That bond is the **Cheapest-to-Deliver (CTD)** and governs the futures contract's effective duration.
3. **Step 3 — Size Your Duration Hedge (`compute_hedge_ratio`) (计算国债期货对冲比率)**  
   Divide your portfolio's DV01 by $\text{DV01}_{\text{CTD}} / \text{CF}_{\text{CTD}}$ to determine exact contract counts.
4. **Step 4 — Generate HTML/SVG Report & Local LM Studio Brief (生成报告与本地 LM Studio 简报)**
   ```bash
   PYTHONPATH=src python3 -m ctd_basis --repo 0.048 --days 90 --lm-studio --report docs/sample_report.html
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   ```
