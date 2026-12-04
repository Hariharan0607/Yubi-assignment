import calendar
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from src.core.models import Bond, BondType, DayCount
from src.daycount.conventions import year_fraction


@dataclass(frozen=True)
class CashFlow:
    date: date
    interest: Decimal
    principal: Decimal

    @property
    def amount(self) -> Decimal:
        return self.interest + self.principal


def add_months(d: date, n: int, anchor_day: int) -> date:
    y, mo = divmod(d.year * 12 + (d.month - 1) + n, 12)
    mo += 1
    return date(y, mo, min(anchor_day, calendar.monthrange(y, mo)[1]))


def period_dates(bond: Bond) -> list[date]:
    """Grid generated backwards from maturity (anchored on the maturity day, so month-end is preserved).
    The first element is the notional start of the first period (<= issue date), so a front stub is
    represented naturally. Zero-coupon bonds use the same grid: it defines the compounding periods."""
    step = 12 // bond.coupon_frequency
    dates, k = [bond.maturity_date], 1
    while True:
        d = add_months(bond.maturity_date, -k * step, bond.maturity_date.day)
        dates.append(d)
        if d <= bond.issue_date:
            break
        k += 1
    return sorted(dates)


def _yf(bond: Bond, a: date, b: date, ps: date, pe: date) -> Decimal:
    return year_fraction(a, b, bond.day_count, ps, pe, bond.coupon_frequency)


def accrual_fraction(bond: Bond, start: date, settle: date, ps: date, pe: date) -> Decimal:
    """Share of the period coupon accrued from `start` to `settle`, measured in the bond's day count."""
    return _yf(bond, start, settle, ps, pe) / _yf(bond, ps, pe, ps, pe)


def regular_coupon(bond: Bond, ps: date, pe: date) -> Decimal:
    """Coupon for one full period. Fixed-coupon conventions (ICMA, 30/360, ISDA) pay face*c/f;
    ACT/360 and ACT/365 pay actual accrual, so the amount varies with period length."""
    if bond.bond_type == BondType.ZERO:
        return Decimal(0)
    if bond.day_count in (DayCount.ACT_360, DayCount.ACT_365):
        return bond.face_value * bond.effective_coupon * _yf(bond, ps, pe, ps, pe)
    return bond.face_value * bond.effective_coupon / bond.coupon_frequency


def generate_cashflows(bond: Bond) -> list[CashFlow]:
    if bond.bond_type == BondType.ZERO:
        return [CashFlow(bond.maturity_date, Decimal(0), bond.face_value)]
    dates = period_dates(bond)
    out = []
    for i in range(1, len(dates)):
        ps, pe = dates[i - 1], dates[i]
        amt = regular_coupon(bond, ps, pe)
        if ps < bond.issue_date:  # front stub: prorate in the bond's day count
            amt = amt * accrual_fraction(bond, bond.issue_date, pe, ps, pe)
        out.append(CashFlow(pe, amt, bond.face_value if i == len(dates) - 1 else Decimal(0)))
    return out
