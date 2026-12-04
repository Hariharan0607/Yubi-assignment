from datetime import date, timedelta
from decimal import Decimal as D
from hypothesis import given, settings, strategies as st
from src.core.models import Bond, BondType, DayCount
from src.pricing.engine import value_at_yield


@st.composite
def bonds_and_settle(draw):
    issue = date(2020, 1, 1) + timedelta(days=draw(st.integers(0, 3000)))
    mat = issue + timedelta(days=draw(st.integers(200, 9000)))
    b = Bond(bond_id="H", bond_type=draw(st.sampled_from([BondType.FIXED, BondType.ZERO])),
             face_value=D(draw(st.integers(100, 100000))),
             coupon_rate=D(draw(st.integers(0, 1200))) / 10000,
             issue_date=issue, maturity_date=mat, coupon_frequency=draw(st.sampled_from([1, 2, 4, 12])),
             day_count=draw(st.sampled_from(list(DayCount))))
    return b, issue + timedelta(days=draw(st.integers(0, (mat - issue).days - 1)))


Y = st.integers(1, 1500).map(lambda x: D(x) / 10000)


@settings(max_examples=150, deadline=None)
@given(bonds_and_settle(), Y)
def test_financial_invariants(bs, y):
    b, s = bs
    v1, v2 = value_at_yield(b, s, y), value_at_yield(b, s, y)
    assert v1 == v2                                                          # 1 determinism
    assert value_at_yield(b, s, y + D("0.0001")).dirty_price < v1.dirty_price  # 2 yield up, price down
    assert v1.accrued_interest >= 0                                          # 3
    assert v1.dirty_price == v1.clean_price + v1.accrued_interest            # 4
    pv = sum((c["interest"] + c["principal"]) * d["df"] for c, d in zip(v1.cashflows, v1.discount_factors))
    assert abs(pv - v1.dirty_price) < D("1e-20")                             # 5
    if b.bond_type == BondType.ZERO:
        assert len(v1.cashflows) == 1                                        # 6
