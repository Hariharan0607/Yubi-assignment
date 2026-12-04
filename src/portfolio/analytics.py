from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from src.core.models import Bond
from src.pricing.engine import value_at_yield, dirty_from_yield


@dataclass
class Holding:
    bond: Bond
    quantity: Decimal
    ytm: Decimal


def _portfolio_irr(flows: list, target: Decimal, freq: int = 2) -> Decimal:
    f = Decimal(freq)
    lo, hi = Decimal("-0.5"), Decimal(5)
    for _ in range(200):
        mid = (lo + hi) / 2
        pv = sum(a / ((1 + mid / f) ** (t * f)) for t, a in flows)
        lo, hi = (mid, hi) if pv > target else (lo, mid)
    return (lo + hi) / 2


def analyze(holdings: list[Holding], settle: date) -> dict:
    rows, flows = [], []
    for h in holdings:
        v = value_at_yield(h.bond, settle, h.ytm)
        mv = v.dirty_price * h.quantity
        rows.append((h, v, mv))
        _, cf_rows = dirty_from_yield(h.bond, settle, h.ytm)
        flows += [(Decimal((c.date - settle).days) / 365, c.amount * h.quantity) for c, _, _ in cf_rows]
    total = sum(mv for _, _, mv in rows)
    if total == 0:
        raise ValueError("empty portfolio")
    return {
        "market_value": total,
        "duration": sum(mv * v.duration for _, v, mv in rows) / total,
        "convexity": sum(mv * v.convexity for _, v, mv in rows) / total,
        "dv01": sum(v.dv01 * h.quantity for h, v, _ in rows),
        "ytm": _portfolio_irr(flows, total),
        "holdings": [{"bond_id": h.bond.bond_id, "market_value": mv, "weight": mv / total,
                      "dv01": v.dv01 * h.quantity, "dv01_contribution": v.dv01 * h.quantity /
                      sum(x.dv01 * y.quantity for y, x, _ in rows)} for h, v, mv in rows],
    }
