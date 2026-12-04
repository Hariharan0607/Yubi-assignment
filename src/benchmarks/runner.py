"""python -m src.benchmarks.runner [--sizes 10 100 1000] [--workers 1 4 8 16] [--out benchmarks/results.json]"""
import argparse, asyncio, json, math, random, statistics, sys, time, tracemalloc, os
try:
    import resource  # POSIX only (Linux/macOS)
except ImportError:  # Windows: CPU/RSS counters unavailable, reported as null
    resource = None
from datetime import date, timedelta
from decimal import Decimal
from src.core.models import Bond
from src.pricing import vectorized as vz
from src.pricing.engine import value_at_yield
from src.pricing.curve_pricing import price_on_curve
from src.yield_curve.curve import bootstrap
from src.concurrency.pool import price_portfolio_async

SETTLE = date(2025, 6, 2)


def _children_cpu():
    if resource is None:
        return None
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def _peak_rss_mb():
    if resource is None:
        return None
    kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return kb / (1024 * 1024) if sys.platform == "darwin" else kb / 1024  # macOS reports bytes


def make_bonds(n: int, seed: int = 42) -> list[Bond]:
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        issue = date(2023, 1, 1) + timedelta(days=rnd.randint(0, 700))
        out.append(Bond(bond_id=f"SYN{i:05d}", face_value=Decimal(1000),
                        coupon_rate=Decimal(rnd.randint(100, 900)) / 10000,
                        issue_date=issue, maturity_date=issue + timedelta(days=365 * rnd.randint(3, 30) + rnd.randint(0, 300)),
                        coupon_frequency=rnd.choice([1, 2, 4, 12])))
    return out


def pct(xs, q):
    """Nearest-rank percentile: the smallest value with at least q% of samples at or below it."""
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, math.ceil(q / 100 * len(xs)) - 1))]


def lat_stats(samples):  # seconds -> ms
    return {"p50_ms": pct(samples, 50) * 1e3, "p95_ms": pct(samples, 95) * 1e3, "p99_ms": pct(samples, 99) * 1e3}


def run(sizes, workers_list, repeats=20, pool_n=1000):
    y = Decimal("0.05")
    res = {"cpu_count": os.cpu_count(), "single_call": {}, "vectorized": {}, "pool": {}, "cache": {}}
    bonds_all = make_bonds(max(sizes))
    s = [time.perf_counter()]
    lat = []
    for b in bonds_all[:min(500, len(bonds_all))]:
        t0 = time.perf_counter(); value_at_yield(b, SETTLE, y); lat.append(time.perf_counter() - t0)
    res["single_call"] = {**lat_stats(lat), "throughput_per_s": len(lat) / sum(lat)}

    for n in sizes:
        bonds = bonds_all[:n]
        prep = vz.prepare(bonds, SETTLE)
        tracemalloc.start(); times = []
        for _ in range(repeats):
            t0 = time.perf_counter(); vz.price_at_yield(prep, 0.05); times.append(time.perf_counter() - t0)
        _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
        res["vectorized"][n] = {**lat_stats(times), "throughput_bonds_per_s": n / statistics.median(times),
                                "peak_mem_mb": peak / 1e6}

    curve = bootstrap([(Decimal("0.5"), Decimal("0.040")), (1, Decimal("0.0415")), (2, Decimal("0.043")),
                       (5, Decimal("0.0455")), (10, Decimal("0.048")), (30, Decimal("0.0495"))])
    for b in bonds_all[:200]:
        price_on_curve(b, SETTLE, curve)
    res["cache"] = {"curve_df_hit_rate": curve.cache.hit_rate, "hits": curve.cache.hits, "misses": curve.cache.misses}

    pool_n = min(pool_n, max(sizes))
    pool_bonds = bonds_all[:pool_n]
    baseline = None
    for w in workers_list:
        c0, r0 = time.process_time(), _children_cpu()
        t0 = time.perf_counter()
        out = asyncio.run(price_portfolio_async(pool_bonds, SETTLE, y, w))
        wall = time.perf_counter() - t0
        r1 = _children_cpu()
        cpu = None if r0 is None else (time.process_time() - c0) + (r1 - r0)
        baseline = baseline or out
        res["pool"][w] = {"bonds": pool_n, "wall_s": wall, "throughput_per_s": pool_n / wall,
                          "cpu_utilization_pct": None if cpu is None else 100 * cpu / wall, "deterministic_vs_1_worker": out == baseline}
    res["peak_rss_mb"] = _peak_rss_mb()
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", type=int, nargs="+", default=[10, 100, 1000, 10000])
    ap.add_argument("--workers", type=int, nargs="+", default=[1, 4, 8, 16])
    ap.add_argument("--out", default="benchmarks/results.json")
    a = ap.parse_args()
    r = run(a.sizes, a.workers)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(r, open(a.out, "w"), indent=2, default=str)
    print(json.dumps(r, indent=2, default=str))
