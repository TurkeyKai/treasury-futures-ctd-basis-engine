"""Pure-Python Bond Futures Conversion Factor, CTD Selection, Gross/Net Basis & Implied Repo."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class DeliverableBond:
    """A deliverable Treasury/Bund bond in a bond futures delivery basket."""

    cusip: str
    coupon_rate: float          # Annual coupon rate (e.g. 0.0425 for 4.25%)
    years_to_maturity: float    # Remaining years from futures delivery date
    clean_price: float          # Quoted clean price per 100 face value
    accrued_interest: float = 0.0
    ytm: float = 0.043          # Yield to maturity (semiannual)
    coupon_freq: int = 2


@dataclass(frozen=True)
class BasisMetrics:
    """Full cash-and-carry basis analytics for one deliverable bond."""

    bond: DeliverableBond
    conversion_factor: float
    invoice_price: float
    dirty_price: float
    gross_basis_32nds: float
    gross_basis_pts: float
    carry_pts: float
    net_basis_pts: float        # BNOC = Gross Basis - Carry (delivery option value)
    implied_repo_rate: float    # Annualized ACT/360 implied repo rate
    dv01_per_100: float
    is_ctd: bool = False


@dataclass(frozen=True)
class FuturesBasketReport:
    """Complete delivery basket analysis with Cheapest-to-Deliver (CTD) selection."""

    futures_price: float
    repo_rate: float
    days_to_delivery: int
    notional_coupon: float
    ctd: BasisMetrics
    futures_dv01_per_100: float
    bonds: list[BasisMetrics]


def compute_conversion_factor(
    coupon_rate: float,
    years_to_maturity: float,
    notional_coupon: float = 0.06,
    freq: int = 2,
) -> float:
    """CME-style bond futures Conversion Factor using standard 6% notional yield discounting.

    Rounds maturity down to the nearest quarter-year (3 months) per CME Treasury conventions.
    """
    if years_to_maturity <= 0 or coupon_rate < 0 or notional_coupon <= 0:
        raise ValueError("Invalid conversion factor inputs.")
    # Round down to complete quarters (CME 10Y/TY convention)
    total_quarters = int(math.floor(years_to_maturity * 4.0 + 1e-9))
    rounded_years = max(0.25, total_quarters / 4.0)
    full_periods = int(math.floor(rounded_years * freq + 1e-9))
    rem_years = rounded_years - full_periods / freq
    v = rem_years * freq  # fraction of a coupon period (0.0 or 0.5)

    r_per = notional_coupon / freq
    c_per = coupon_rate / freq
    # Present value at next coupon date
    if full_periods == 0:
        pv_next = 1.0 + c_per
    else:
        annuity = (1.0 - (1.0 + r_per) ** (-full_periods)) / r_per
        pv_next = c_per * (1.0 + annuity) + (1.0 + r_per) ** (-full_periods)
        # If no fractional period, bond settles immediately after a coupon (no immediate coupon)
        if v < 1e-9:
            pv_next -= c_per

    if v > 1e-9:
        pv_settle = pv_next / ((1.0 + r_per) ** v)
        accrued_cf = c_per * (1.0 - v)
        cf = pv_settle - accrued_cf
    else:
        cf = pv_next
    return round(cf, 4)


def bond_dv01_per_100(
    coupon_rate: float,
    years_to_maturity: float,
    ytm: float,
    freq: int = 2,
) -> float:
    """Analytical price DV01 (dollar value of 1 bp parallel yield move) per 100 face."""
    n = max(1, int(round(years_to_maturity * freq)))
    c = (coupon_rate / freq) * 100.0

    def _px(y: float) -> float:
        r = y / freq
        pv = sum(c / ((1.0 + r) ** t) for t in range(1, n + 1))
        pv += 100.0 / ((1.0 + r) ** n)
        return pv

    return round(0.5 * (_px(ytm - 0.0001) - _px(ytm + 0.0001)), 6)


def compute_hedge_ratio(target_dv01: float, ctd_dv01: float, ctd_cf: float) -> float:
    """Number of futures contracts (per unit face) needed to hedge target bond DV01."""
    if ctd_dv01 <= 0 or ctd_cf <= 0:
        raise ValueError("ctd_dv01 and ctd_cf must be positive.")
    futures_dv01 = ctd_dv01 / ctd_cf
    return round(target_dv01 / futures_dv01, 4)


def analyze_futures_basket(
    bonds: Sequence[DeliverableBond],
    futures_price: float,
    repo_rate: float = 0.048,
    days_to_delivery: int = 90,
    notional_coupon: float = 0.06,
) -> FuturesBasketReport:
    """Rank deliverable bonds by Implied Repo Rate (highest IRR = Cheapest-to-Deliver)."""
    if not bonds:
        raise ValueError("Deliverable bond basket cannot be empty.")
    if futures_price <= 0 or days_to_delivery <= 0:
        raise ValueError("futures_price and days_to_delivery must be positive.")

    t_act360 = days_to_delivery / 360.0
    t_act365 = days_to_delivery / 365.0
    raw: list[BasisMetrics] = []

    for b in bonds:
        cf = compute_conversion_factor(b.coupon_rate, b.years_to_maturity, notional_coupon, b.coupon_freq)
        dirty = b.clean_price + b.accrued_interest
        accrued_at_deliv = b.accrued_interest + (b.coupon_rate * 100.0) * t_act365
        invoice = futures_price * cf + accrued_at_deliv
        gross_basis = b.clean_price - futures_price * cf
        # Carry = Coupon income over holding period - Repo financing cost on dirty price
        coupon_income = (b.coupon_rate * 100.0) * t_act365
        financing_cost = dirty * repo_rate * t_act360
        carry = coupon_income - financing_cost
        net_basis = gross_basis - carry
        irr = ((invoice - dirty) / dirty) * (360.0 / days_to_delivery)
        dv01 = bond_dv01_per_100(b.coupon_rate, b.years_to_maturity, b.ytm, b.coupon_freq)
        raw.append(
            BasisMetrics(
                bond=b,
                conversion_factor=cf,
                invoice_price=round(invoice, 4),
                dirty_price=round(dirty, 4),
                gross_basis_32nds=round(gross_basis * 32.0, 2),
                gross_basis_pts=round(gross_basis, 4),
                carry_pts=round(carry, 4),
                net_basis_pts=round(net_basis, 4),
                implied_repo_rate=round(irr, 6),
                dv01_per_100=dv01,
                is_ctd=False,
            )
        )

    # Highest Implied Repo Rate (equivalently lowest Net Basis) is the CTD
    ctd_idx = max(range(len(raw)), key=lambda i: raw[i].implied_repo_rate)
    final: list[BasisMetrics] = []
    for i, m in enumerate(raw):
        final.append(BasisMetrics(**{**m.__dict__, "is_ctd": (i == ctd_idx)}))
    ctd = final[ctd_idx]
    fut_dv01 = round(ctd.dv01_per_100 / ctd.conversion_factor, 6)
    return FuturesBasketReport(
        futures_price=futures_price,
        repo_rate=repo_rate,
        days_to_delivery=days_to_delivery,
        notional_coupon=notional_coupon,
        ctd=ctd,
        futures_dv01_per_100=fut_dv01,
        bonds=final,
    )


def sample_ust_10y_basket() -> tuple[list[DeliverableBond], float]:
    """Illustrative CME 10-Year US Treasury (TY) deliverable basket (~6.5Y-9.5Y remaining)."""
    bonds = [
        DeliverableBond("UST 3.875% Aug33", 0.03875, 6.75, 97.62, accrued_interest=0.95, ytm=0.0428),
        DeliverableBond("UST 4.000% Feb34", 0.04000, 7.25, 98.18, accrued_interest=1.10, ytm=0.0430),
        DeliverableBond("UST 4.250% Nov34", 0.04250, 8.00, 99.45, accrued_interest=0.65, ytm=0.0433),
        DeliverableBond("UST 4.500% May35", 0.04500, 8.50, 101.10, accrued_interest=1.20, ytm=0.0434),
        DeliverableBond("UST 4.625% Nov35", 0.04625, 9.00, 102.05, accrued_interest=0.80, ytm=0.0435),
    ]
    return bonds, 111.35
