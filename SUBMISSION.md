# SUBMISSION
**Submission Header:** Problem 1 – High-Precision Bond Pricing Engine
**Candidate Name:** Hariharan B
**Institution & Roll Identifier:** Anna University College of Engineering Guindy|2023103704
**GitHub Repository Link:** https://github.com/Hariharan0607/Yubi-assignment
**Target Commit Hash:** [9237d8887b173b8bcc573d0f9cd5359214255c06]

## 1. Problem Definition
Build a deterministic, high-throughput bond pricer that honours term-sheet conventions (day counts, schedules, stubs, month-ends), uses market data (yield curves), explains every number, and quantifies sensitivity to rates and demand (elasticity). Money maths must be exact and reproducible; speed must not compromise auditability.

## 2. Solution Approach with usecase
1. A trader loads bonds (CSV/API) and a dated par curve; the curve is bootstrapped once and cached.
2. Price from a yield or a clean price. The response carries clean, dirty, accrued, YTM, duration, convexity, DV01, cash flows, discount factors and written steps.
3. Stress it: key-rate durations, five curve scenarios, portfolio analytics, demand-elasticity scenarios.
4. Price thousands of bonds through the NumPy batch path or the worker pool.

Trade-offs: **Decimal (40 digits) is the source of truth; NumPy float64 is a speed path** cross-checked against it. Coupons follow the bond's day count; discounting uses the street period-fraction convention.

## 3. User Interface Design wherever applicable
React/TypeScript terminal-style workstation, F1–F8 screens: command center, bond explorer, pricing workbench (audit trail), curve studio, risk, scenarios, portfolio, performance.

## 4. System Architecture & Technical Approach
Price `P = Σ CF_k·(1+y/f)^-k`, `k = w + n` (periods after next coupon). YTM solves `P(y) = P*` with Newton–Raphson (`P' = −Σ CF_k·k/f·(1+y/f)^-(k+1)`), falling back to bisection on [−50 %, 500 %], where P is strictly decreasing. Macaulay `Σ CF·DF·t / P`, modified `= Mac/(1+y/f)`, DV01 `= ModDur·P·10⁻⁴`.
Curve: zero rates `z(t)`, linear interpolation, `DF = e^{−zt}`; bootstrapping bisects each pillar so the par bond reprices to 1. KRD: ±1 bp central bump per pillar (triangular via interpolation).
Choices: a backward-from-maturity schedule anchors month-ends and yields front stubs; LRU caches curves and DFs; `ProcessPoolExecutor` (Decimal is CPU-bound, so threads can't help) with ordered chunks; padded cash-flow matrices make batch pricing pure array math.

## 5. Invariants, Concurrency & Edge Conditions
Guaranteed: determinism; yield↑⇒price↓; accrued ≥ 0; dirty = clean + accrued (exact); Σ CF·DF = dirty (1e-20); zero-coupon ⇒ one cash flow; identical results for any worker count.
Tests (60+, with Hypothesis): 600-case seeded adversarial fuzz (all types, day counts, frequencies, 1-day to 30-year, month-ends, stubs); closed-form zero-coupon prices; settlement on/after maturity or before issue; Feb-29 issue; negative and 500 % yields; 360-coupon monthly bond; unsolvable prices rejected; bootstrap reprices par to 1e-25; NumPy = Decimal to 1e-8; bad bonds and market data rejected.

## 6. Empirical Benchmarks & Performance Metrics
Environment: Windows laptop, 8 logical cores (AMD Ryzen 3 5300U, 4 cores/8 threads, 8 GB RAM), Python 3.12.10, 40-digit Decimal; seeded synthetic bonds (3–30y, all frequencies), one shared curve; single run (laptop timings vary ±30 %, ratios are stable).
Decimal engine, one process: p50 10.8 ms, p95 74 ms, p99 92 ms, 52 bonds/s. NumPy batch at 10 / 100 / 1,000 / 10,000 bonds: 68k / 61k / 39k / 40k bonds/s (p50 251 ms and 145 MB at 10k) — **~760× the Decimal loop**.
Worker pool, 1,000 Decimal bonds, 1 / 4 / 8 / 16 workers: 73 / 209 / 224 / 161 bonds/s (**3.07× at 8 workers**; 16 workers oversubscribe the 4 physical cores). Output is bit-identical for every worker count. Cache hit rate 50 %.

## 7. Trade-Off Analysis & Scalability Limits
Exactness vs speed (Decimal vs float; batch agrees to ~1e-9). Floating coupons use a flat projection, not a forward curve. Linear zero interpolation is stable but gives kinked forwards.
At 10×: (a) the Decimal path (~19 ms/bond single-process, 224 bonds/s on 8 cores) needs ~7 min for 100k bonds ⇒ route bulk pricing to the NumPy path and keep Decimal for audit re-verification of a sample, plus shard by portfolio across machines; (b) batch memory is linear (≈1.4 GB at 100k) ⇒ chunked streaming; (c) in-memory repository ⇒ Postgres with read replicas; (d) per-process curve caches ⇒ shared cache (Redis) keyed by curve hash.

## 8. AI Assistance Audit Log (Mandatory)
Tools: Claude (Anthropic) for design, code and tests.
**Bug 1 (economic, material):** AI-generated zero-coupon pricing discounted over at most one period (5-year zero priced 975.61, not 781.20). All six invariants still passed because they test self-consistency. Found while wiring day counts; fixed by indexing each cash flow on the period grid; guarded by closed-form tests.
**Bug 2:** dirty ≠ clean + accrued by 1 ulp on 1 of 400 fuzz cases (rounding); dirty is now defined as clean + accrued.
**Bug 3:** the AI's percentile helper used banker's rounding and reported the maximum as p99; a unit test caught it, now nearest-rank.
