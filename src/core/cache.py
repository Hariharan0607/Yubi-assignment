from collections import OrderedDict


class LRUCache:
    """Bounded LRU with hit/miss accounting (feeds the cache-hit-rate benchmark)."""
    def __init__(self, capacity: int = 8192):
        self.capacity, self._d, self.hits, self.misses = capacity, OrderedDict(), 0, 0

    def get(self, key):
        if key in self._d:
            self._d.move_to_end(key)
            self.hits += 1
            return self._d[key]
        self.misses += 1
        return None

    def put(self, key, value):
        self._d[key] = value
        self._d.move_to_end(key)
        if len(self._d) > self.capacity:
            self._d.popitem(last=False)

    @property
    def hit_rate(self) -> float:
        n = self.hits + self.misses
        return self.hits / n if n else 0.0
