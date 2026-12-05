# YieldForge — Deterministic Fixed-Income Pricing & Risk Engine
**Problem 1 – High-Precision Bond Pricing Engine.** Decimal-precision pricing, yield-curve bootstrapping, risk analytics and scenarios, with a NumPy batch path and a process-pool path. Every valuation returns its cash flows, discount factors and calculation steps.

## Run it (one command, ~1 minute)
```bash
make run
```
(equivalent: `docker build -t yieldforge . && docker run --rm yieldforge`)

Builds the image and runs the end-to-end demo on `sample_data/`: curve bootstrapping, pricing, key-rate durations, five scenarios, portfolio analytics, 300 adversarial invariant cases and a reduced benchmark. The exit code is non-zero if any invariant fails. Dependencies are pinned in `requirements.txt` (Python 3.12.7 image).

Other commands: `make test` (pytest + coverage in the container) · `make api` (FastAPI on :8000, docs at `/docs`) · full benchmark: `python -m src.benchmarks.runner` · frontend: `cd frontend && npm ci && npm run dev` (API must be on :8000).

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

## Benchmarks
Environment: Windows laptop, 8 logical cores (CPU: AMD Ryzen 3 5300U, 4 cores / 8 threads, RAM: 8.0 GB), Python 3.12.10, 40-digit Decimal. Data: seeded synthetic bonds (`make_bonds`, seed 42): 3–30y maturities, annual/semi/quarterly/monthly coupons, one shared curve. Single run, laptop on its normal power plan, so absolute numbers vary ±30 % between runs; ratios are stable.

| Path | Size | p50 | p95 | p99 | Throughput |
|---|---|---|---|---|---|
| Decimal engine (1 process) | 500 calls | 10.8 ms | 74.1 ms | 91.8 ms | 52 bonds/s |
| NumPy batch | 10 | 0.15 ms | 0.17 ms | 0.34 ms | 68k bonds/s |
| NumPy batch | 100 | 1.6 ms | 2.8 ms | 2.9 ms | 61k bonds/s |
| NumPy batch | 1,000 | 25.3 ms | 30.4 ms | 31.0 ms | 39k bonds/s |
| NumPy batch | 10,000 | 251 ms | 269 ms | 286 ms | 40k bonds/s |

NumPy batch is ~760× the single-process Decimal loop. Batch memory: 145 MB at 10,000 bonds (linear).

Worker pool, 1,000 Decimal bonds (asyncio + `ProcessPoolExecutor`):
| Workers | Wall time | Throughput | Speed-up vs 1 | Output identical |
|---|---|---|---|---|
| 1 | 13.7 s | 73 bonds/s | 1.00× | yes |
| 4 | 4.8 s | 209 bonds/s | 2.87× | yes |
| 8 | 4.5 s | 224 bonds/s | 3.07× | yes |
| 16 | 6.2 s | 161 bonds/s | 2.20× | yes |

Scaling flattens at the physical core count and falls at 16 workers (more processes than cores: process start-up on Windows and context switching dominate). Curve-DF cache hit rate: 50 % (7,214 hits / 7,145 misses). CPU-utilization and peak-RSS counters are POSIX-only and report `null` on Windows.

## Limitations
Floating bonds use a flat projection of the current fixing. Postgres adapter not implemented (in-memory repository; compose provisions the DB). Frontend is syntax-checked but was not compiled or browser-tested in the build sandbox.
