from datetime import date
from decimal import Decimal
from src.cashflow.schedule import generate_cashflows
from src.core.models import Bond
from src.pricing.engine import accrued_interest
from src.yield_curve.curve import ZeroCurve


def price_on_curve(bond: Bond, settle: date, curve: ZeroCurve) -> dict:
    ai = accrued_interest(bond, settle)  # also validates settlement
    rows = []
    for c in generate_cashflows(bond):
        if c.date > settle:
            t = Decimal((c.date - settle).days) / 365
            rows.append((c, t, curve.df(t)))
    dirty = sum(c.amount * df for c, _, df in rows)
    return {"dirty": dirty, "clean": dirty - ai, "accrued": ai,
            "discount_factors": [{"date": c.date.isoformat(), "t": t, "df": df} for c, t, df in rows]}
