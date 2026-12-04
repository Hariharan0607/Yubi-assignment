"""Deterministic Decimal pricing.

Conventions (documented so they can be defended):
* Discounting: periodic compounding at the coupon frequency. A cash flow i periods after the next
  coupon date is discounted by (1 + y/f)^-(w + i), where w = days(settle, next) / days(prev, next).
* Accrued interest: period coupon x accrual fraction in the BOND'S day count (ICMA, ISDA, 30/360, ACT/360, ACT/365).
* Zero-coupon bonds: accrued = 0 (clean = dirty); compounding periods come from the same backward grid.
* Floating bonds: flat projection of the current fixing (no forward-curve projection)."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, getcontext
from src.cashflow.schedule import accrual_fraction, generate_cashflows, period_dates, regular_coupon
from src.core.models import Bond, BondType

getcontext().prec = 40
ONE = Decimal(1)


@dataclass
class Valuation:
    bond_id: str
    clean_price: Decimal
    dirty_price: Decimal
    accrued_interest: Decimal
    yield_to_maturity: Decimal
    duration: Decimal  # modified
    macaulay_duration: Decimal
    convexity: Decimal
    dv01: Decimal
    cashflows: list = field(default_factory=list)
    discount_factors: list = field(default_factory=list)
    calculation_steps: list = field(default_factory=list)


def _period_context(bond: Bond, settle: date):
    if not (bond.issue_date <= settle < bond.maturity_date):
        raise ValueError("settlement must be in [issue, maturity)")
    dates = period_dates(bond)
    for i in range(1, len(dates)):
        if dates[i - 1] <= settle < dates[i]:
            prev, nxt = dates[i - 1], dates[i]
            return prev, nxt, Decimal((nxt - settle).days) / Decimal((nxt - prev).days), dates, i
    raise ValueError("settlement outside schedule")


def discount_schedule(bond: Bond, settle: date):
    """(w, [(cashflow, k)]) where k is the discount exponent in coupon periods."""
    _, _, w, dates, j = _period_context(bond, settle)
    idx = {d: i for i, d in enumerate(dates)}
    rows = [(c, w + (idx[c.date] - j)) for c in generate_cashflows(bond) if c.date > settle]
    return w, rows


def accrued_interest(bond: Bond, settle: date) -> Decimal:
    prev, nxt, _, _, _ = _period_context(bond, settle)
    if bond.bond_type == BondType.ZERO:
        return Decimal(0)
    start = max(prev, bond.issue_date)
    return regular_coupon(bond, prev, nxt) * accrual_fraction(bond, start, settle, prev, nxt)


def dirty_from_yield(bond: Bond, settle: date, y: Decimal):
    base = ONE + y / bond.coupon_frequency
    if base <= 0:
        raise ValueError("yield too low: 1 + y/f must be positive")
    _, sched = discount_schedule(bond, settle)
    total, rows = Decimal(0), []
    for c, k in sched:
        df = ONE / (base ** k)
        total += c.amount * df
        rows.append((c, k, df))
    return total, rows


def solve_ytm(bond: Bond, settle: date, dirty_target: Decimal,
              tol: Decimal = Decimal("1e-25"), max_iter: int = 50) -> Decimal:
    if dirty_target <= 0:
        raise ValueError("price must be positive")
    f = Decimal(bond.coupon_frequency)
    lo, hi = Decimal("-0.5"), Decimal(5)
    if dirty_from_yield(bond, settle, lo)[0] < dirty_target or dirty_from_yield(bond, settle, hi)[0] > dirty_target:
        raise ValueError("price outside solvable yield range (-50% .. 500%)")
    y = bond.effective_coupon or Decimal("0.05")
    for _ in range(max_iter):  # Newton-Raphson
        p, rows = dirty_from_yield(bond, settle, y)
        diff = p - dirty_target
        if abs(diff) < tol:
            return y
        dp = -sum(c.amount * k / f / ((ONE + y / f) ** (k + 1)) for c, k, _ in rows)
        if dp == 0:
            break
        y_new = y - diff / dp
        if y_new <= -f + Decimal("1e-6"):
            break
        y = y_new
    for _ in range(300):  # bisection fallback: price strictly decreasing in y
        mid = (lo + hi) / 2
        if dirty_from_yield(bond, settle, mid)[0] > dirty_target:
            lo = mid
        else:
            hi = mid
        if hi - lo < Decimal("1e-28"):
            break
    return (lo + hi) / 2


def value_at_yield(bond: Bond, settle: date, y: Decimal) -> Valuation:
    dirty, rows = dirty_from_yield(bond, settle, y)
    ai = accrued_interest(bond, settle)
    clean = dirty - ai
    dirty = clean + ai  # exact identity at reported precision (avoids 1-ulp rounding drift)
    f = Decimal(bond.coupon_frequency)
    mac = sum(c.amount * df * (k / f) for c, k, df in rows) / dirty
    mod = mac / (ONE + y / f)
    conv = sum(c.amount * k * (k + 1) / ((ONE + y / f) ** (k + 2)) for c, k, _ in rows) / (f * f * dirty)
    dv01 = mod * dirty / 10000
    steps = [
        f"DF_k = (1 + {y}/{f})^-k, k = w + (periods after next coupon); day count = {bond.day_count.value}",
        f"dirty = sum(CF_k * DF_k) = {dirty}",
        f"accrued = {ai}; clean = dirty - accrued = {clean}",
        f"Macaulay = {mac}; Modified = {mod}; Convexity = {conv}; DV01 = {dv01}",
    ]
    return Valuation(
        bond.bond_id, clean, dirty, ai, y, mod, mac, conv, dv01,
        cashflows=[{"date": c.date.isoformat(), "interest": c.interest, "principal": c.principal} for c, _, _ in rows],
        discount_factors=[{"date": c.date.isoformat(), "t_periods": k, "df": df} for c, k, df in rows],
        calculation_steps=steps)


def price_from_clean(bond: Bond, settle: date, clean_price: Decimal) -> Valuation:
    y = solve_ytm(bond, settle, clean_price + accrued_interest(bond, settle))
    v = value_at_yield(bond, settle, y)
    v.calculation_steps.insert(0, f"YTM solved from clean={clean_price} (Newton, bisection fallback)")
    return v
