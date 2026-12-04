"""Zero curve (continuous compounding, linear interpolation on zero rates, flat extrapolation)
and par-yield bootstrapping. All Decimal."""
import bisect
from decimal import Decimal, getcontext
from typing import Callable, Iterable
from src.core.cache import LRUCache

getcontext().prec = 40
ONE = Decimal(1)


class ZeroCurve:
    def __init__(self, pillars: Iterable[tuple]):
        pts = sorted((Decimal(t), Decimal(z)) for t, z in pillars)
        if not pts or pts[0][0] <= 0 or len({t for t, _ in pts}) != len(pts):
            raise ValueError("pillars need positive, unique maturities")
        self.pillars = tuple(pts)
        self._ts = [t for t, _ in pts]
        self.cache = LRUCache()

    def zero(self, t) -> Decimal:
        t, p = Decimal(t), self.pillars
        if t <= p[0][0]:
            return p[0][1]
        if t >= p[-1][0]:
            return p[-1][1]
        i = bisect.bisect_right(self._ts, t)
        (t0, z0), (t1, z1) = p[i - 1], p[i]
        return z0 + (z1 - z0) * (t - t0) / (t1 - t0)

    def df(self, t) -> Decimal:
        t = Decimal(t)
        if t <= 0:
            return ONE
        hit = self.cache.get(t)
        if hit is not None:
            return hit
        v = (-self.zero(t) * t).exp()
        self.cache.put(t, v)
        return v

    def spot(self, t, freq: int = 2) -> Decimal:
        """Periodically compounded spot rate implied by the discount factor."""
        f = Decimal(freq)
        return f * (self.df(t) ** (-ONE / (f * Decimal(t))) - ONE)

    def forward(self, t1, t2) -> Decimal:
        """Continuously compounded forward rate between t1 < t2."""
        t1, t2 = Decimal(t1), Decimal(t2)
        if t2 <= t1:
            raise ValueError("t2 must exceed t1")
        return (-self.df(t2).ln() + (self.df(t1).ln() if t1 > 0 else 0)) / (t2 - t1)

    def shifted(self, fn: Callable[[Decimal], Decimal]) -> "ZeroCurve":
        return ZeroCurve([(t, z + Decimal(fn(t))) for t, z in self.pillars])

    def bumped(self, i: int, delta: Decimal) -> "ZeroCurve":
        pts = list(self.pillars)
        pts[i] = (pts[i][0], pts[i][1] + Decimal(delta))
        return ZeroCurve(pts)


def bootstrap(par_quotes: Iterable[tuple], freq: int = 2) -> ZeroCurve:
    """par_quotes: (maturity_years, par_coupon_rate). Maturities must be multiples of 1/freq.
    Maturities <= 1/freq are treated as simple money-market rates."""
    f = Decimal(freq)
    pillars = []
    for T, c in sorted((Decimal(T), Decimal(c)) for T, c in par_quotes):
        n = T * f
        if n != n.to_integral_value():
            raise ValueError(f"maturity {T} is not a multiple of 1/{freq}")
        if T <= 1 / f:
            pillars.append((T, -(ONE / (ONE + c * T)).ln() / T))
            continue
        times = [Decimal(i) / f for i in range(1, int(n))]

        def par_error(z):
            cv = ZeroCurve(pillars + [(T, z)])
            return sum(c / f * cv.df(t) for t in times) + (ONE + c / f) * cv.df(T) - ONE

        lo, hi = Decimal("-0.2"), Decimal(2)  # par price decreasing in z
        for _ in range(130):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if par_error(mid) > 0 else (lo, mid)
        pillars.append((T, (lo + hi) / 2))
    return ZeroCurve(pillars)
