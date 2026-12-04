"""One-command end-to-end demo:  python -m src.cli demo   (target: < 3 minutes, typically < 1)."""
import argparse, json, os, sys, time
from datetime import date
from decimal import Decimal
from pathlib import Path
from src.benchmarks.runner import run as run_benchmark
from src.core.invariants import INVARIANTS, fuzz
from src.database.repository import InMemoryBondRepository
from src.market_data.store import MarketDataStore
from src.portfolio.analytics import Holding, analyze
from src.pricing.curve_pricing import price_on_curve
from src.pricing.engine import price_from_clean
from src.risk.krd import key_rate_durations
from src.simulation.scenarios import run_scenario

ROOT = Path(__file__).resolve().parents[1]
SETTLE = date(2025, 6, 2)


def fmt(x, d=4):
    return f"{float(x):,.{d}f}"


def section(t):
    print(f"\n=== {t} ===")


def demo(bench: bool = True, fuzz_cases: int = 300) -> int:
    t0 = time.perf_counter()
    repo = InMemoryBondRepository()
    r = repo.import_csv((ROOT / "sample_data/bonds.csv").read_text())
    print(f"Loaded {r['imported']} bonds from sample_data/bonds.csv ({len(r['errors'])} rejected rows)")
    store = MarketDataStore(ROOT / "sample_data/par_curve.csv")
    curve = store.get_curve(SETTLE)
    store.get_curve(SETTLE)  # second lookup demonstrates the market-data cache
    print(f"Market data {SETTLE}: curve bootstrapped; cache hit rate {store.cache.hit_rate:.0%}")

    section("Bootstrapped curve")
    print(f"{'tenor':>6} {'zero%':>8} {'spot%':>8} {'DF':>9} {'1y fwd%':>9}")
    for t in (1, 2, 5, 10, 30):
        print(f"{t:>5}y {fmt(curve.zero(t) * 100):>8} {fmt(curve.spot(t) * 100):>8} {fmt(curve.df(t), 6):>9} {fmt(curve.forward(t, t + 1) * 100):>9}")

    section("Pricing on the curve (clean price, implied YTM, risk)")
    print(f"{'bond':<9} {'clean':>10} {'accrued':>9} {'YTM%':>8} {'mod.dur':>8} {'convex':>9} {'DV01':>8}")
    holdings = []
    for b in repo.search():
        px = price_on_curve(b, SETTLE, curve)
        v = price_from_clean(b, SETTLE, px["clean"])
        holdings.append(Holding(b, Decimal(10), v.yield_to_maturity))
        print(f"{b.bond_id:<9} {fmt(v.clean_price, 2):>10} {fmt(v.accrued_interest, 2):>9} {fmt(v.yield_to_maturity * 100, 3):>8} "
              f"{fmt(v.duration, 3):>8} {fmt(v.convexity, 2):>9} {fmt(v.dv01, 4):>8}")

    focus = repo.get("UST-10Y")
    section("Key-rate durations (UST-10Y)")
    k = key_rate_durations(focus, SETTLE, curve)
    print("  ".join(f"{t}y:{fmt(v, 3)}" for t, v in k["krd"].items()), f"| sum {fmt(k['sum_krd'], 3)}")

    section("Scenarios (UST-10Y, 100bp)")
    for name in ("bull", "bear", "parallel", "steepening", "flattening"):
        s = run_scenario(focus, SETTLE, curve, name, Decimal(100))
        print(f"{name:<11} price {fmt(s['scenario_price'], 2):>9}  change {fmt(s['pct_change'], 3):>8}%")

    section("Portfolio (10 units each, implied YTMs)")
    p = analyze(holdings, SETTLE)
    print(f"MV {fmt(p['market_value'], 2)} | duration {fmt(p['duration'], 3)} | convexity {fmt(p['convexity'], 2)} | "
          f"DV01 {fmt(p['dv01'], 2)} | YTM {fmt(p['ytm'] * 100, 3)}%")

    section(f"Invariant fuzzing ({fuzz_cases} adversarial random bonds, seed 7)")
    fz = fuzz(fuzz_cases, seed=7)
    for name in INVARIANTS:
        print(f"{name:<30} {fz['passed'][name]:>5}/{fz['cases']}")
    status = 0 if not fz["failures"] else 1
    if fz["failures"]:
        print("FAILURES:", json.dumps(fz["failures"][:3], default=str, indent=2))

    if bench:
        section("Benchmark (reduced; full run: python -m src.benchmarks.runner)")
        res = run_benchmark([10, 100, 1000], [1, 4], repeats=5, pool_n=200)
        sc = res["single_call"]
        print(f"cores={res['cpu_count']}  Decimal engine: p50 {sc['p50_ms']:.2f}ms p95 {sc['p95_ms']:.2f}ms p99 {sc['p99_ms']:.2f}ms ({sc['throughput_per_s']:.0f} bonds/s)")
        for n, v in res["vectorized"].items():
            print(f"  NumPy batch n={n:>5}: p50 {v['p50_ms']:.2f}ms  {v['throughput_bonds_per_s']:,.0f} bonds/s  peak {v['peak_mem_mb']:.1f}MB")
        for w, v in res["pool"].items():
            print(f"  pool workers={w}: {v['throughput_per_s']:.0f} bonds/s, deterministic={v['deterministic_vs_1_worker']}")
        print(f"  curve DF cache hit rate {res['cache']['curve_df_hit_rate']:.1%}")
        os.makedirs(ROOT / "benchmarks", exist_ok=True)
        (ROOT / "benchmarks/demo_results.json").write_text(json.dumps(res, indent=2, default=str))

    print(f"\nDONE in {time.perf_counter() - t0:.1f}s — invariants {'PASS' if status == 0 else 'FAIL'}")
    return status


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="yieldforge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="end-to-end run on sample data")
    d.add_argument("--no-bench", action="store_true")
    d.add_argument("--fuzz", type=int, default=300)
    a = ap.parse_args()
    sys.exit(demo(not a.no_bench, a.fuzz))
