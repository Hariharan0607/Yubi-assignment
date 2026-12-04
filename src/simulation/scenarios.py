from datetime import date
from decimal import Decimal
from src.core.models import Bond
from src.pricing.curve_pricing import price_on_curve
from src.yield_curve.curve import ZeroCurve

BP = Decimal("0.0001")


def _clip(x, lo=Decimal(-1), hi=Decimal(1)):
    return max(lo, min(hi, x))


def shift_fn(name: str, bp: Decimal, pivot: Decimal = Decimal(5)):
    """Returns shift(t) in rate units. bull: yields fall; bear: yields rise.
    steepening: short end down / long end up (2*bp spread change across the pivot band);
    flattening is the mirror image."""
    bp = Decimal(bp)
    if name == "parallel":
        return lambda t: bp * BP
    if name == "bull":
        return lambda t: -abs(bp) * BP
    if name == "bear":
        return lambda t: abs(bp) * BP
    if name == "steepening":
        return lambda t: abs(bp) * BP * _clip((Decimal(t) - pivot) / pivot)
    if name == "flattening":
        return lambda t: -abs(bp) * BP * _clip((Decimal(t) - pivot) / pivot)
    raise ValueError(f"unknown scenario {name}")


def run_scenario(bond: Bond, settle: date, curve: ZeroCurve, name: str, bp: Decimal = Decimal(100)) -> dict:
    base = price_on_curve(bond, settle, curve)
    scen_curve = curve.shifted(shift_fn(name, bp))
    new = price_on_curve(bond, settle, scen_curve)
    up = price_on_curve(bond, settle, curve.shifted(lambda t: BP))["dirty"]
    return {"scenario": name, "bp": Decimal(bp), "base_price": base["clean"], "scenario_price": new["clean"],
            "pnl": new["dirty"] - base["dirty"],
            "pct_change": (new["dirty"] - base["dirty"]) / base["dirty"] * 100,
            "sensitivity_dv01": base["dirty"] - up}
