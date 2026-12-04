"""Demand models Q(P). Elasticity E = (dQ/dP) * P / Q."""
from decimal import Decimal


class DemandModel:
    def quantity(self, p: Decimal) -> Decimal: ...
    def elasticity(self, p: Decimal) -> Decimal: ...


class Linear(DemandModel):          # Q = a - b P
    def __init__(self, a, b):
        self.a, self.b = Decimal(a), Decimal(b)
        if self.b <= 0:
            raise ValueError("b must be > 0")
    def quantity(self, p):
        return max(Decimal(0), self.a - self.b * Decimal(p))
    def elasticity(self, p):
        q = self.quantity(p)
        return -self.b * Decimal(p) / q if q else Decimal("-Infinity")


class Exponential(DemandModel):     # Q = a e^{-b P}
    def __init__(self, a, b):
        self.a, self.b = Decimal(a), Decimal(b)
        if self.a <= 0 or self.b <= 0:
            raise ValueError("a, b must be > 0")
    def quantity(self, p):
        return self.a * (-self.b * Decimal(p)).exp()
    def elasticity(self, p):
        return -self.b * Decimal(p)


class Logarithmic(DemandModel):     # Q = a - b ln P
    def __init__(self, a, b):
        self.a, self.b = Decimal(a), Decimal(b)
        if self.b <= 0:
            raise ValueError("b must be > 0")
    def quantity(self, p):
        if Decimal(p) <= 0:
            raise ValueError("price must be > 0")
        return max(Decimal(0), self.a - self.b * Decimal(p).ln())
    def elasticity(self, p):
        q = self.quantity(p)
        return -self.b / q if q else Decimal("-Infinity")


MODELS = {"linear": Linear, "exponential": Exponential, "logarithmic": Logarithmic}


def compare(model: DemandModel, base_price, scenario_prices: dict) -> dict:
    q0 = model.quantity(base_price)
    out = {"base": {"price": Decimal(base_price), "quantity": q0, "elasticity": model.elasticity(base_price)}}
    for name, p in scenario_prices.items():
        q = model.quantity(p)
        out[name] = {"price": Decimal(p), "quantity": q, "elasticity": model.elasticity(p),
                     "quantity_change_pct": (q - q0) / q0 * 100 if q0 else None}
    return out
