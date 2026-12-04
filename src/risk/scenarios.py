from datetime import date
from decimal import Decimal
from src.core.models import Bond
from src.pricing.engine import value_at_yield


def parallel_shift(bond: Bond, settle: date, y0: Decimal, shift_bp: Decimal) -> dict:
    base = value_at_yield(bond, settle, y0)
    new = value_at_yield(bond, settle, y0 + shift_bp / 10000)
    return {"base_price": base.clean_price, "scenario_price": new.clean_price,
            "pct_change": (new.dirty_price - base.dirty_price) / base.dirty_price * 100,
            "dv01": base.dv01}
