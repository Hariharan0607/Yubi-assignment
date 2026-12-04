import time
from datetime import date
from src.benchmarks.runner import make_bonds
from src.pricing import vectorized as vz


def test_vectorized_1000_bonds_under_100ms():
    prep = vz.prepare(make_bonds(1000), date(2025, 6, 2))
    t0 = time.perf_counter(); vz.price_at_yield(prep, 0.05)
    assert time.perf_counter() - t0 < 0.1
