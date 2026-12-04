from datetime import date
from decimal import Decimal as D
import pytest
from src.core.cache import LRUCache
from src.core.models import Bond
from src.core.serialize import jsonable
from src.demand.models import Exponential, Linear, Logarithmic
from src.risk.scenarios import parallel_shift
from src.simulation.scenarios import shift_fn


def test_lru_eviction_and_hit_rate():
    c = LRUCache(2)
    assert c.hit_rate == 0.0
    c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3)   # evicts b (least recently used)
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3
    assert c.hits == 3 and c.misses == 1 and c.hit_rate == 0.75


def test_parallel_shift_yield_based():
    b = Bond(bond_id="P", face_value=D(1000), coupon_rate=D("0.05"), issue_date=date(2024, 1, 15), maturity_date=date(2034, 1, 15))
    up, dn = parallel_shift(b, date(2024, 1, 15), D("0.05"), D(100)), parallel_shift(b, date(2024, 1, 15), D("0.05"), D(-100))
    assert up["pct_change"] < 0 < dn["pct_change"]


def test_unknown_scenario_and_bad_demand_params():
    with pytest.raises(ValueError):
        shift_fn("sideways", D(10))
    for m in (Linear, Exponential, Logarithmic):
        with pytest.raises(ValueError):
            m(100, 0)
    assert Linear(10, 1).quantity(50) == 0 and Linear(10, 1).elasticity(50) == D("-Infinity")
    assert Logarithmic(1, 1).quantity(100) == 0
    with pytest.raises(ValueError):
        Logarithmic(100, 5).quantity(0)


def test_jsonable_handles_nested_types():
    out = jsonable({"d": D("1.50"), "t": date(2025, 1, 2), "l": [D(1), (D(2),)]})
    assert out == {"d": "1.50", "t": "2025-01-02", "l": ["1", ["2"]]}
