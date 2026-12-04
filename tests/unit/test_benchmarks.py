from src.benchmarks.runner import lat_stats, make_bonds, pct, run


def test_percentiles():
    xs = [i / 1000 for i in range(1, 101)]
    assert pct(xs, 50) == 0.05 and pct(xs, 99) == 0.099 and pct(xs, 100) == 0.1
    s = lat_stats(xs)
    assert s["p50_ms"] <= s["p95_ms"] <= s["p99_ms"]


def test_make_bonds_is_deterministic():
    a, b = make_bonds(20, seed=1), make_bonds(20, seed=1)
    assert [x.model_dump() for x in a] == [x.model_dump() for x in b]
    assert [x.model_dump() for x in a] != [x.model_dump() for x in make_bonds(20, seed=2)]


def test_run_report_structure():
    r = run([10, 50], [1, 2], repeats=3, pool_n=20)
    assert set(r) >= {"single_call", "vectorized", "pool", "cache"}
    assert r["vectorized"][50]["throughput_bonds_per_s"] > 0
    assert all(v["deterministic_vs_1_worker"] for v in r["pool"].values())
    assert 0 <= r["cache"]["curve_df_hit_rate"] <= 1
