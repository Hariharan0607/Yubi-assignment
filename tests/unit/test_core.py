from datetime import date
from decimal import Decimal as D
from src.core.models import Bond, BondType, DayCount
from src.daycount.conventions import year_fraction, days_30_360
from src.cashflow.schedule import generate_cashflows
from src.pricing.engine import value_at_yield, price_from_clean


def bond(**kw):
    base = dict(bond_id="B1", face_value=D(1000), coupon_rate=D("0.05"),
                issue_date=date(2024, 1, 15), maturity_date=date(2029, 1, 15))
    base.update(kw)
    return Bond(**base)


def test_par_bond_prices_at_par():
    v = value_at_yield(bond(), date(2024, 1, 15), D("0.05"))
    assert abs(v.clean_price - 1000) < D("1e-9")


def test_isda_leap_year():
    got = year_fraction(date(2023, 7, 1), date(2024, 7, 1), DayCount.ACT_ACT_ISDA)
    assert got == D(184) / D(365) + D(182) / D(366)


def test_30_360_month_end():
    assert days_30_360(date(2024, 1, 31), date(2024, 3, 31)) == 60


def test_front_stub_prorated():
    b = bond(issue_date=date(2024, 3, 1))
    cfs = generate_cashflows(b)
    assert cfs[0].interest < b.face_value * b.coupon_rate / 2
    assert cfs[-1].principal == b.face_value


def test_month_end_anchor():
    b = bond(issue_date=date(2024, 2, 29), maturity_date=date(2029, 8, 31))
    assert {c.date.day for c in generate_cashflows(b)} <= {28, 29, 31}


def test_ytm_roundtrip():
    b, s = bond(), date(2025, 4, 20)
    v = value_at_yield(b, s, D("0.0637"))
    assert abs(price_from_clean(b, s, v.clean_price).yield_to_maturity - D("0.0637")) < D("1e-15")


def test_floating_at_par():
    b = bond(bond_type=BondType.FLOATING, reference_rate=D("0.04"), spread=D("0.01"))
    assert abs(value_at_yield(b, date(2024, 1, 15), D("0.05")).clean_price - 1000) < D("1e-9")
