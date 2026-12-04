# AI Audit Log
**Tools:** Claude (Anthropic) — architecture review, code and test generation. Numerics were executed and checked; AI output was never accepted unverified.

## 1. Zero-coupon bonds discounted over one period (material pricing bug)
*Generated logic:* `period_dates` returned `[issue, maturity]` for zero-coupon bonds and the exponent was `k = w + i`, so a 5-year zero got `k ≤ 1` period.
*Symptom:* 5y zero @ 5 % (semi-annual) priced 975.61; closed form `1000 / 1.025^10 = 781.20`. The six invariants all passed — they verify internal consistency, not economic correctness.
*Diagnosis:* noticed while wiring day-count conventions, by hand-computing a zero-coupon price.
*Fix:* zero bonds use the same backward period grid; each cash flow's exponent is its index on the grid (`discount_schedule`); the vectorized path reuses it. Closed-form regression tests (semi-annual and quarterly) added.
*Lesson:* invariants need independent oracle tests (closed forms), not only self-consistency.

## 2. dirty ≠ clean + accrued (rounding)
Failed 1 of 400 random bonds: `clean = dirty − ai` then `clean + ai` differed by 1 ulp at 40-digit precision. Fix: report `dirty = clean + ai`. 3,000-case re-run: 0 failures.

## 3. Smaller issues
* KRD test tolerance 1e-8 was too tight for a 1 bp central difference (observed 7e-8 on duration 8.0 — O(bp²) error); relaxed to 1e-6 with the reason documented.
* `day_count` was stored but ignored by pricing; accrued interest and coupons now follow the bond's convention.
* Frontend chart wrapped `ResponsiveContainer` around a non-chart component (chart would not size); wrapper order fixed.
* Unsolvable prices silently returned a bracket bound from the bisection; now raise `ValueError`.
