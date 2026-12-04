"""Seeded adversarial fuzz (runs without Hypothesis): every invariant must hold on every case."""
from src.core.invariants import INVARIANTS, fuzz


def test_all_invariants_hold_under_fuzz():
    r = fuzz(600, seed=2026)
    assert r["failures"] == [], r["failures"][:2]
    assert all(r["passed"][k] == r["cases"] for k in INVARIANTS)
