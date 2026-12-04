"""Adversarial / edge-condition tests. Expected values are derived independently of the engine."""
from datetime import date, timedelta
from decimal import Decimal as D
import pytest
from src.core.models import Bond, BondType, DayCount
from src.cashflow.schedule import generate_cashflows
from src.pricing.engine import accrued_interest, price_from_clean, value_at_yield


def bond(**kw):
    base = dict(bond_id="E", face_value=D(1000), coupon_rate=D("0.05"),
                issue_date=date(2024, 1, 15), maturity_date=date(2029, 1, 15))
    base.update(kw)
    return Bond(**base)


def test_zero_coupon_matches_closed_form():  # regression: zero bonds were once discounted over 1 period
    z = bond(bond_type=BondType.ZERO, issue_date=date(2025, 6, 2), maturity_date=date(2030, 6, 2))
    v = value_at_yield(z, date(2025, 6, 2), D("0.05"))
    assert abs(v.clean_price - D(1000) / D("1.025") ** 10) < D("1e-25")
    assert v.accrued_interest == 0 and len(v.cashflows) == 1


def test_zero_coupon_quarterly_compounding_closed_form():
    z = bond(bond_type=BondType.ZERO, coupon_frequency=4, issue_date=date(2025, 6, 2), maturity_date=date(2032, 6, 2))
    assert abs(value_at_yield(z, date(2025, 6, 2), D("0.06")).clean_price - D(1000) / D("1.015") ** 28) < D("1e-25")


def test_settlement_on_coupon_date_has_zero_accrued():
    v = value_at_yield(bond(), date(2025, 1, 15), D("0.05"))
    assert v.accrued_interest == 0 and v.clean_price == v.dirty_price


@pytest.mark.parametrize("settle", [date(2029, 1, 15), date(2030, 1, 1), date(2023, 12, 31)])
def test_settlement_outside_life_rejected(settle):
    with pytest.raises(ValueError):
        value_at_yield(bond(), settle, D("0.05"))


def test_invalid_bonds_rejected():
    with pytest.raises(ValueError):
        bond(maturity_date=date(2024, 1, 15))
    with pytest.raises(ValueError):
        bond(coupon_frequency=3)
    with pytest.raises(ValueError):
        bond(face_value=D(0))
    with pytest.raises(ValueError):
        bond(bond_type=BondType.FLOATING)  # no reference rate


def test_leap_day_issue_schedule_is_sane():
    b = bond(issue_date=date(2024, 2, 29), maturity_date=date(2029, 2, 28))
    cfs = generate_cashflows(b)
    ds = [c.date for c in cfs]
    assert ds == sorted(set(ds)) and ds[-1] == b.maturity_date
    assert sum(c.principal for c in cfs) == b.face_value
    assert cfs[0].interest < cfs[1].interest  # short front stub


def test_negative_yield_prices_above_par_and_roundtrips():
    b, s = bond(), date(2024, 1, 15)
    v = value_at_yield(b, s, D("-0.01"))
    assert v.clean_price > 1000
    assert abs(price_from_clean(b, s, v.clean_price).yield_to_maturity - D("-0.01")) < D("1e-15")


def test_extreme_yields():
    b, s = bond(), date(2024, 1, 15)
    assert 0 < value_at_yield(b, s, D(5)).clean_price < 200
    with pytest.raises(ValueError):
        value_at_yield(b, s, D(-2))  # 1 + y/f = 0


def test_one_day_to_maturity():
    b, s = bond(), date(2029, 1, 14)
    v = value_at_yield(b, s, D("0.05"))
    w = D(1) / D(184)  # period 2028-07-15 -> 2029-01-15 has 184 days
    assert abs(v.dirty_price - D(1025) / D("1.025") ** w) < D("1e-25")
    assert abs(price_from_clean(b, s, v.clean_price).yield_to_maturity - D("0.05")) < D("1e-15")


def test_monthly_thirty_year_bond():
    b = bond(coupon_frequency=12, issue_date=date(2025, 6, 2), maturity_date=date(2055, 6, 2))
    assert len(generate_cashflows(b)) == 360
    assert abs(value_at_yield(b, date(2025, 6, 2), D("0.05")).clean_price - 1000) < D("1e-9")


def test_deep_discount_and_unsolvable_prices():
    b, s = bond(), date(2024, 1, 15)
    v = price_from_clean(b, s, D(200))
    assert v.yield_to_maturity > D("0.3") and abs(value_at_yield(b, s, v.yield_to_maturity).clean_price - 200) < D("1e-15")
    for bad in (D(0), D(-5), D("1e9")):
        with pytest.raises(ValueError):
            price_from_clean(b, s, bad)


def test_accrued_uses_the_bonds_day_count():
    s = date(2025, 3, 1)  # coupon 30 per half-year; Jan15 -> Mar1 = 45 actual days, 46 30/360 days
    mk = lambda dc: bond(issue_date=date(2025, 1, 15), maturity_date=date(2030, 1, 15), coupon_rate=D("0.06"), day_count=dc)
    assert abs(accrued_interest(mk(DayCount.ACT_ACT_ICMA), s) - D(30) * 45 / 181) < D("1e-25")
    assert abs(accrued_interest(mk(DayCount.ACT_ACT_ISDA), s) - D(30) * 45 / 181) < D("1e-25")
    assert abs(accrued_interest(mk(DayCount.THIRTY_360), s) - D(30) * 46 / 180) < D("1e-25")
    assert abs(accrued_interest(mk(DayCount.ACT_360), s) - D(1000) * D("0.06") * 45 / 360) < D("1e-25")
    assert abs(accrued_interest(mk(DayCount.ACT_365), s) - D(1000) * D("0.06") * 45 / 365) < D("1e-25")


def test_act360_coupons_follow_actual_days():
    b = bond(coupon_rate=D("0.06"), day_count=DayCount.ACT_360, issue_date=date(2025, 1, 15), maturity_date=date(2027, 1, 15))
    cfs = generate_cashflows(b)
    assert abs(cfs[0].interest - D(60) * 181 / 360) < D("1e-25") and cfs[0].interest != cfs[1].interest
