# SUBMISSION
**Submission Header:** Problem 1 – High-Precision Bond Pricing Engine
**Candidate Name:** [Full Name]
**Institution & Roll Identifier:** [College Name | Roll Number]
**GitHub Repository Link:** [URL]
**Target Commit Hash:** [SHA]

## 1. Problem Definition
Build a deterministic, high-throughput bond pricer that honours term-sheet conventions (day counts, coupon schedules, stubs, month-ends), uses market data (yield curves), explains every number, and quantifies price sensitivity to rates and to demand (elasticity). Money maths must be exact and reproducible; speed must not compromise auditability.

## 2. Solution Approach with usecase
1. A trader loads bonds (CSV/API) and a dated par curve; the curve is bootstrapped once and cached.
2. Price from a yield or a clean price. The response carries clean, dirty, accrued, YTM, duration, convexity, DV01, cash flows, discount factors and written steps.
3. Stress it: key-rate durations, five curve scenarios (bull, bear, parallel, steepening, flattening), portfolio analytics, demand-elasticity scenarios.
4. Price thousands of bonds through the NumPy batch path or the worker pool.

Trade-offs: **Decimal (40 digits) is the source of truth; NumPy float64 is a speed path** cross-checked against it. Coupons follow the bond's day count; discounting uses the street period-fraction convention.

## 3. User Interface Design wherever applicable
Terminal-style React/TypeScript workstation (not an admin template): ticker, F1–F8 navigation, glass panels, monospace numerics. Screens: Command Center, Bond Explorer, Pricing Workbench (cash-flow and DF charts, audit trail), Curve Studio (live bp-shift overlay), Risk Center, Scenario Lab, Portfolio Hub, Performance Observatory.

## 4. System Architecture & Technical Approach
Price `P = Σ CF_k·(1+y/f)^-k`, `k = w + n` (periods after next coupon). YTM solves `P(y) = P*` with Newton–Raphson (`P' = −Σ CF_k·k/f·(1+y/f)^-(k+1)`), falling back to bisection on [−50 %, 500 %], where P is strictly decreasing. Macaulay `Σ CF·DF·t / P`, modified `= Mac/(1+y/f)`, DV01 `= ModDur·P·10⁻⁴`.
Curve: zero rates `z(t)`, linear interpolation, `DF = e^{−zt}`; bootstrapping bisects each pillar so the par bond reprices to 1. KRD: ±1 bp central bump per pillar (triangular via interpolation).
Choices: backward-from-maturity schedule anchors month-ends and yields front stubs naturally; LRU caches curves and DFs; `ProcessPoolExecutor` (Decimal is CPU-bound, threads can't help) with ordered chunks; padded cash-flow matrices make batch pricing pure array math.

## 5. Invariants, Concurrency & Edge Conditions
Guaranteed: determinism; yield↑⇒price↓; accrued ≥ 0; dirty = clean + accrued (exact); Σ CF·DF = dirty (1e-20); zero-coupon ⇒ one cash flow; identical results for any worker count.
Tests (38 locally verified, plus Hypothesis): 600-case seeded adversarial fuzz (all types, day counts, frequencies, 1-day to 30-year, month-ends, stubs); closed-form zero-coupon prices; settlement on coupon date, at/after maturity, before issue; Feb-29 issue; negative and 500 % yields; 1-day-to-maturity; 360-coupon monthly bond; unsolvable prices rejected; bootstrap reprices par to 1e-25; NumPy = Decimal to 1e-8; invalid bonds and bad market data rejected.

## 6. Empirical Benchmarks & Performance Metrics
Environment: Python 3.12, **1 vCPU**, Linux sandbox, seeded synthetic bonds (3–30y, all frequencies), 40-digit Decimal. [Replace with your machine's numbers before submitting.]
Decimal engine: p50 4.1 ms, p95 28.3 ms, p99 34.6 ms, 136 bonds/s. NumPy batch: 10 / 100 / 1,000 / 10,000 bonds = 137k / 180k / 124k / 121k bonds/s (82 ms p50 at 10k, 145 MB) — **~890× over Decimal**. Pool (1/4/8/16 workers): 151 / 145 / 140 / 142 bonds/s — flat because of one core; output identical. DF cache hit rate 50 %.

## 7. Trade-Off Analysis & Scalability Limits
Exactness vs speed (Decimal vs float; batch agrees to ~1e-9 relative). Flat projection of floating coupons instead of a forward-curve projection. Linear zero interpolation is stable but gives kinked forwards.
At 10×: (a) Decimal path ≈ 7 ms/bond ⇒ shard by portfolio across machines; (b) batch memory grows linearly (≈1.4 GB at 100k bonds) ⇒ chunked streaming; (c) in-memory repository ⇒ Postgres with read replicas; (d) per-process curve caches ⇒ shared cache (Redis) keyed by curve hash.

## 8. AI Assistance Audit Log (Mandatory)
Tools: Claude (Anthropic) for design, code and tests.
**Bug 1 (economic, material):** AI-generated zero-coupon pricing discounted over at most one period (5-year zero priced 975.61, not 781.20). All six invariants still passed because they test self-consistency. Found while wiring day counts; fixed by indexing each cash flow on the period grid; guarded by closed-form tests.
**Bug 2:** dirty ≠ clean + accrued by 1 ulp on 1 of 400 fuzz cases (rounding); dirty is now defined as clean + accrued.
