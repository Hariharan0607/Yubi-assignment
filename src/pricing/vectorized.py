"""NumPy batch pricer (float64). Cash flows are prepared once (stubs/irregular periods included),
then pricing is pure array math. Decimal engine remains the source of truth for audits."""
from dataclasses import dataclass
from datetime import date
import numpy as np
from src.core.models import Bond
from src.pricing.engine import accrued_interest, discount_schedule


@dataclass
class PreparedBatch:
    cf: np.ndarray      # (B, N) cash amounts, zero padded
    k: np.ndarray       # (B, N) period exponents (w + i)
    t: np.ndarray       # (B, N) years from settlement (ACT/365) for curve discounting
    freq: np.ndarray    # (B,)
    accrued: np.ndarray # (B,)


def prepare(bonds: list[Bond], settle: date) -> PreparedBatch:
    rows = [discount_schedule(b, settle)[1] for b in bonds]
    B, N = len(bonds), max(len(r) for r in rows)
    cf, k, t = np.zeros((B, N)), np.zeros((B, N)), np.zeros((B, N))
    for i, sched in enumerate(rows):
        for j, (c, kk) in enumerate(sched):
            cf[i, j], k[i, j], t[i, j] = float(c.amount), float(kk), (c.date - settle).days / 365
    return PreparedBatch(cf, k, t, np.array([b.coupon_frequency for b in bonds], float),
                         np.array([float(accrued_interest(b, settle)) for b in bonds]))


def price_at_yield(p: PreparedBatch, y) -> dict:
    y = np.broadcast_to(np.asarray(y, float), p.freq.shape)
    base = 1.0 + y / p.freq
    df = base[:, None] ** (-p.k)
    pv = p.cf * df
    dirty = pv.sum(1)
    mac = (pv * (p.k / p.freq[:, None])).sum(1) / dirty
    mod = mac / base
    conv = (p.cf * p.k * (p.k + 1) * base[:, None] ** (-(p.k + 2))).sum(1) / (p.freq ** 2 * dirty)
    return {"dirty": dirty, "clean": dirty - p.accrued, "mod_duration": mod, "convexity": conv,
            "dv01": mod * dirty / 1e4}


def price_on_curve(p: PreparedBatch, curve) -> np.ndarray:
    """Shared curve: one interpolation over the whole time grid."""
    ts = np.array([float(t) for t, _ in curve.pillars])
    zs = np.array([float(z) for _, z in curve.pillars])
    df = np.exp(-np.interp(p.t, ts, zs) * p.t)
    return (p.cf * df).sum(1)
