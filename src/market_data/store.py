"""Market data: dated par-yield quotes -> cached, reusable ZeroCurve objects."""
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from src.core.cache import LRUCache
from src.yield_curve.curve import ZeroCurve, bootstrap


class MarketDataStore:
    def __init__(self, path: str | Path, freq: int = 2, capacity: int = 32):
        self.freq = freq
        self.cache = LRUCache(capacity)
        self._quotes: dict[date, list[tuple[Decimal, Decimal]]] = defaultdict(list)
        with open(path, newline="") as fh:
            for n, row in enumerate(csv.DictReader(fh), start=2):
                try:
                    as_of, t, r = date.fromisoformat(row["as_of"].strip()), Decimal(row["maturity_years"]), Decimal(row["par_rate"])
                except Exception as e:
                    raise ValueError(f"{path}:{n}: bad quote row ({e})") from e
                if t <= 0 or not r.is_finite():
                    raise ValueError(f"{path}:{n}: maturity must be > 0 and rate finite")
                if any(t == x for x, _ in self._quotes[as_of]):
                    raise ValueError(f"{path}:{n}: duplicate maturity {t} for {as_of}")
                self._quotes[as_of].append((t, r))

    def dates(self) -> list[date]:
        return sorted(self._quotes)

    def quotes(self, as_of: date) -> list[tuple[Decimal, Decimal]]:
        if as_of not in self._quotes:
            raise ValueError(f"no market data for {as_of}")
        return sorted(self._quotes[as_of])

    def get_curve(self, as_of: date) -> ZeroCurve:
        """Bootstrapping is the expensive step, so curves are cached per as-of date."""
        hit = self.cache.get(as_of)
        if hit is not None:
            return hit
        curve = bootstrap(self.quotes(as_of), self.freq)
        self.cache.put(as_of, curve)
        return curve
