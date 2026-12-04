# YieldForge — Deterministic Fixed-Income Pricing & Risk Engine
**Problem 1 – High-Precision Bond Pricing Engine.** Decimal-precision pricing, yield-curve bootstrapping, risk analytics and scenarios, with a NumPy batch path and a process-pool path. Every valuation returns its cash flows, discount factors and calculation steps.

## Run it (one command, ~1 minute)
```bash
make freeze   # ONCE, on your machine: pins every dependency into requirements.txt (commit the result)
make run      # docker build + docker run: end-to-end demo on sample data
```
`make run` loads `sample_data/`, bootstraps a curve, prices bonds, runs key-rate durations, five scenarios, portfolio analytics, **300 adversarial invariant cases**, and a reduced benchmark. Exit code is non-zero if any invariant fails.
Without Docker: `pip install -r requirements.txt && python -m src.cli demo`.

Other commands: `make test` (pytest + coverage in the container) · `make api` (FastAPI on :8000, docs at `/docs`) · `python -m src.benchmarks.runner` (full benchmark → `benchmarks/results.json`) · frontend: `cd frontend && npm ci && npm run dev` (API must be on :8000).

## Architecture
```
 HTTP (FastAPI; Decimals serialized as strings)   CLI (python -m src.cli demo)   React UI (F1–F8)
        │
 database/   InMemoryBondRepository (CRUD, search, CSV import with per-row errors; Postgres adapter = same interface)
 portfolio/  MV, duration, convexity, DV01, IRR-YTM, risk contribution
 simulation/ bull · bear · parallel · steepening · flattening     risk/ KRD, effective duration
 demand/     linear · exponential · logarithmic Q(P), elasticity
 ─────────────────────────────────────────────────────────────
 pricing/    engine.py (Decimal source of truth) · curve_pricing.py · vectorized.py (NumPy float64)
 yield_curve/ZeroCurve + par bootstrapper      market_data/ dated quotes -> cached curves
 cashflow/   backward schedule, front stubs, month-end anchor      daycount/ ISDA, ICMA, 360, 365, 30/360
 core/       models · invariants (executable) · LRU cache · lossless serializer
 concurrency/ asyncio + ProcessPoolExecutor      benchmarks/ runner
```

## Conventions (defendable choices)
* Discounting: `DF_k = (1 + y/f)^-k`, `k = w + periods after next coupon`, `w = days(settle,next)/days(prev,next)`.
* Accrued: period coupon × accrual fraction in the **bond's own day count** (ICMA, ISDA, 30/360, ACT/360, ACT/365). ACT/360 and ACT/365 bonds pay actual-accrual coupons; the others pay `face·c/f`.
* Zero-coupon: one cash flow, compounding on the same period grid, accrued = 0. Floating: flat projection of the current fixing.
* Curve: continuously-compounded zero rates, linear interpolation, flat extrapolation; bootstrapped from par yields.

## Invariants (executable in `src/core/invariants.py`, fuzzed + Hypothesis)
1 same input ⇒ same output · 2 yield↑ ⇒ price↓ · 3 accrued ≥ 0 · 4 dirty = clean + accrued · 5 Σ CF·DF = dirty · 6 zero-coupon ⇒ exactly one cash flow. Plus: closed-form zero-coupon prices, par bonds at par, bootstrap reprices par instruments to 1e-25, NumPy batch = Decimal to 1e-8, results identical for any worker count.

## API (OpenAPI at `/docs`)
`/bonds` (CRUD, search, `/bonds/import`) · `/pricing` (yield or clean price in) · `/yieldcurve` · `/risk` (KRD) · `/scenario` · `/portfolio` · `/demand` · `/benchmark`.

## Benchmarks (sandbox: Python 3.12, **1 vCPU**, Linux; synthetic seeded bonds, 3–30y, all frequencies; re-run on your hardware)
| Path | Size | p50 | p95 | p99 | Throughput |
|---|---|---|---|---|---|
| Decimal engine | 500 calls | 4.12 ms | 28.3 ms | 34.6 ms | 136 bonds/s |
| NumPy batch | 10 | 0.07 ms | 1.28 ms | 1.28 ms | 137k bonds/s |
| NumPy batch | 100 | 0.56 ms | 3.07 ms | 3.07 ms | 180k bonds/s |
| NumPy batch | 1,000 | 8.0 ms | 11.3 ms | 11.3 ms | 124k bonds/s |
| NumPy batch | 10,000 | 82 ms | 104 ms | 104 ms | 121k bonds/s |

Worker pool, 1,000 Decimal bonds, 1/4/8/16 workers: 151/145/140/142 bonds/s at ~99 % CPU, bit-identical output. **Flat because the host had one core** — expect near-linear scaling to the physical core count elsewhere. Curve-DF cache hit rate 50 %. Batch memory 145 MB at 10k bonds.

## Limitations
Floating bonds use a flat projection of the current fixing. Postgres adapter not implemented (in-memory repository; compose provisions the DB). Frontend is syntax-checked but was not compiled or browser-tested in the build sandbox.
