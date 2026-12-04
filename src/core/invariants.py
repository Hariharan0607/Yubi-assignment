"""Executable financial invariants. Used by the CLI, the test-suite and (via fuzz) as an adversarial generator."""
import random
from datetime import date, timedelta
from decimal import Decimal
from src.core.models import Bond, BondType, DayCount
from src.pricing.engine import value_at_yield

INVARIANTS = ["determinism", "yield_up_price_down", "accrued_nonnegative", "dirty_eq_clean_plus_accrued",
              "pv_cashflows_eq_price", "zero_coupon_single_cashflow"]
BP = Decimal("0.0001")


def check_all(bond: Bond, settle: date, y: Decimal) -> dict[str, bool]:
    v1, v2 = value_at_yield(bond, settle, y), value_at_yield(bond, settle, y)
    pv = sum((c["interest"] + c["principal"]) * d["df"] for c, d in zip(v1.cashflows, v1.discount_factors))
    return {
        "determinism": v1 == v2,
        "yield_up_price_down": value_at_yield(bond, settle, y + BP).dirty_price < v1.dirty_price,
        "accrued_nonnegative": v1.accrued_interest >= 0,
        "dirty_eq_clean_plus_accrued": v1.dirty_price == v1.clean_price + v1.accrued_interest,
        "pv_cashflows_eq_price": abs(pv - v1.dirty_price) < Decimal("1e-20"),
        "zero_coupon_single_cashflow": bond.bond_type != BondType.ZERO or len(v1.cashflows) == 1,
    }


def random_case(rnd: random.Random) -> tuple[Bond, date, Decimal]:
    """Adversarial generator: all bond types, day counts, frequencies, month-ends, stubs, 1-day to 30y."""
    issue = date(2000, 1, 1) + timedelta(days=rnd.randint(0, 9000))
    mat = issue + timedelta(days=rnd.choice([1, 2, 7, 31, 90, rnd.randint(100, 11000), rnd.randint(100, 11000)]))
    kind = rnd.choice(list(BondType))
    bond = Bond(bond_id="FZ", bond_type=kind, face_value=Decimal(rnd.randint(100, 100000)),
                coupon_rate=Decimal(rnd.randint(0, 1500)) / 10000 if kind == BondType.FIXED else Decimal(0),
                reference_rate=Decimal(rnd.randint(0, 1000)) / 10000 if kind == BondType.FLOATING else None,
                spread=Decimal(rnd.randint(0, 200)) / 10000 if kind == BondType.FLOATING else Decimal(0),
                issue_date=issue, maturity_date=mat, coupon_frequency=rnd.choice([1, 2, 4, 12]),
                day_count=rnd.choice(list(DayCount)))
    settle = issue + timedelta(days=rnd.randint(0, (mat - issue).days - 1))
    return bond, settle, Decimal(str(round(rnd.uniform(-0.01, 0.25), 6)))


def fuzz(n: int, seed: int = 0) -> dict:
    rnd, passed, failures = random.Random(seed), {k: 0 for k in INVARIANTS}, []
    for _ in range(n):
        bond, settle, y = random_case(rnd)
        res = check_all(bond, settle, y)
        for k, ok in res.items():
            passed[k] += ok
        bad = [k for k, ok in res.items() if not ok]
        if bad:
            failures.append({"failed": bad, "bond": bond.model_dump(mode="python") if hasattr(bond, "model_dump") else str(bond),
                             "settle": settle.isoformat(), "y": str(y)})
    return {"cases": n, "seed": seed, "passed": passed, "failures": failures}
