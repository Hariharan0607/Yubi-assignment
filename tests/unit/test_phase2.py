import asyncio
from datetime import date
from decimal import Decimal as D
import numpy as np
from src.core.models import Bond
from src.yield_curve.curve import bootstrap, ZeroCurve
from src.pricing.curve_pricing import price_on_curve
from src.pricing.engine import value_at_yield
from src.pricing import vectorized as vz
from src.risk.krd import key_rate_durations, effective_duration
from src.simulation.scenarios import run_scenario
from src.portfolio.analytics import Holding, analyze
from src.demand.models import Linear, Exponential, Logarithmic, compare
from src.concurrency.pool import price_portfolio_async

S = date(2025, 6, 2)
PAR = [(D("0.5"), D("0.040")), (1, D("0.0415")), (2, D("0.043")), (3, D("0.044")), (5, D("0.0455")),
       (7, D("0.047")), (10, D("0.048")), (30, D("0.0495"))]


def bond(i="B", c="0.05", mat=date(2035, 6, 2), freq=2, issue=date(2025, 6, 2)):
    return Bond(bond_id=i, face_value=D(1000), coupon_rate=D(c), issue_date=issue, maturity_date=mat, coupon_frequency=freq)


def test_bootstrap_reprices_par_instruments():
    curve = bootstrap(PAR)
    for T, c in PAR[1:]:
        T = D(T); n = int(T * 2)
        pv = sum(D(c) / 2 * curve.df(D(i) / 2) for i in range(1, n)) + (1 + D(c) / 2) * curve.df(T)
        assert abs(pv - 1) < D("1e-25"), (T, pv)


def test_forward_consistent_with_discount_factors():
    cv = bootstrap(PAR)
    f = cv.forward(2, 5)
    assert abs(cv.df(5) - cv.df(2) * (-f * 3).exp()) < D("1e-30")


def test_extrapolation_flat_and_interpolation_between_pillars():
    cv = ZeroCurve([(1, D("0.04")), (2, D("0.05"))])
    assert cv.zero(0.25) == D("0.04") and cv.zero(10) == D("0.05") and abs(cv.zero(1.5) - D("0.045")) < D("1e-30")


def test_par_bond_on_bootstrapped_curve_prices_near_par():
    cv = bootstrap(PAR)
    b = bond(c="0.048", mat=date(2035, 6, 2))
    p = price_on_curve(b, S, cv)["dirty"]
    assert abs(p - 1000) < 3   # act/365 vs 30/360-style grid -> small basis difference only


def test_krd_sum_equals_effective_duration():
    cv = bootstrap(PAR); b = bond()
    k = key_rate_durations(b, S, cv)
    assert abs(k["sum_krd"] - effective_duration(b, S, cv)) < D("1e-6")  # O(bp^2) finite-difference error


def test_scenarios_direction_and_twist():
    cv = bootstrap(PAR); b = bond(mat=date(2045, 6, 2))
    assert run_scenario(b, S, cv, "bull")["pct_change"] > 0
    assert run_scenario(b, S, cv, "bear")["pct_change"] < 0
    # long bond loses on steepening, gains on flattening (long end moves)
    assert run_scenario(b, S, cv, "steepening", D(50))["pct_change"] < 0
    assert run_scenario(b, S, cv, "flattening", D(50))["pct_change"] > 0


def test_portfolio_additivity():
    hs = [Holding(bond("A", mat=date(2030, 6, 2)), D(10), D("0.045")), Holding(bond("B", mat=date(2040, 6, 2)), D(5), D("0.05"))]
    r = analyze(hs, S)
    va, vb = [value_at_yield(h.bond, S, h.ytm) for h in hs]
    assert abs(r["market_value"] - (va.dirty_price * 10 + vb.dirty_price * 5)) < D("1e-20")
    assert abs(r["dv01"] - (va.dv01 * 10 + vb.dv01 * 5)) < D("1e-20")
    assert D("0.045") < r["ytm"] < D("0.05")
    assert abs(sum(h["dv01_contribution"] for h in r["holdings"]) - 1) < D("1e-20")


def test_demand_elasticity_matches_finite_difference():
    for m in (Linear(100, D("0.5")), Exponential(100, D("0.01")), Logarithmic(100, 5)):
        p, h = D(40), D("0.000001")
        fd = (m.quantity(p + h) - m.quantity(p - h)) / (2 * h) * p / m.quantity(p)
        assert abs(fd - m.elasticity(p)) < D("1e-6")
    out = compare(Linear(100, D("0.5")), 40, {"bull": 38})
    assert out["bull"]["quantity"] > out["base"]["quantity"]


def test_vectorized_matches_decimal():
    bonds = [bond(str(i), c=str(0.02 + i / 100), mat=date(2028 + i, 3, 15), freq=f, issue=date(2024, 9, 10))
             for i, f in enumerate([1, 2, 4, 12, 2, 4])]
    prep = vz.prepare(bonds, S)
    r = vz.price_at_yield(prep, 0.0525)
    for i, b in enumerate(bonds):
        v = value_at_yield(b, S, D("0.0525"))
        assert abs(r["dirty"][i] - float(v.dirty_price)) < 1e-8
        assert abs(r["clean"][i] - float(v.clean_price)) < 1e-8
        assert abs(r["mod_duration"][i] - float(v.duration)) < 1e-9
        assert abs(r["convexity"][i] - float(v.convexity)) < 1e-8
        assert abs(r["dv01"][i] - float(v.dv01)) < 1e-9


def test_worker_count_does_not_change_results():
    bonds = [bond(str(i), mat=date(2028 + i % 20, 6, 2)) for i in range(40)]
    a = asyncio.run(price_portfolio_async(bonds, S, D("0.05"), 1))
    b = asyncio.run(price_portfolio_async(bonds, S, D("0.05"), 4))
    assert a == b and [r[0] for r in a] == [x.bond_id for x in bonds]
