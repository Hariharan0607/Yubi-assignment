from datetime import date
from decimal import Decimal
from src.core.models import Bond
from src.pricing.curve_pricing import price_on_curve
from src.yield_curve.curve import ZeroCurve

BP = Decimal("0.0001")


def key_rate_durations(bond: Bond, settle: date, curve: ZeroCurve) -> dict:
    """Central-difference KRD per curve pillar (1bp bump; linear interpolation makes the bump triangular).
    sum(KRD) equals effective parallel duration up to O(bp^2)."""
    p0 = price_on_curve(bond, settle, curve)["dirty"]
    krds = {}
    for i, (t, _) in enumerate(curve.pillars):
        up = price_on_curve(bond, settle, curve.bumped(i, BP))["dirty"]
        dn = price_on_curve(bond, settle, curve.bumped(i, -BP))["dirty"]
        krds[str(t)] = (dn - up) / (2 * p0 * BP)
    return {"krd": krds, "sum_krd": sum(krds.values())}


def effective_duration(bond: Bond, settle: date, curve: ZeroCurve) -> Decimal:
    p0 = price_on_curve(bond, settle, curve)["dirty"]
    up = price_on_curve(bond, settle, curve.shifted(lambda t: BP))["dirty"]
    dn = price_on_curve(bond, settle, curve.shifted(lambda t: -BP))["dirty"]
    return (dn - up) / (2 * p0 * BP)
