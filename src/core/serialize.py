"""Lossless JSON: Decimals become strings (FastAPI's default would round-trip them through float)."""
from dataclasses import asdict, is_dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


def jsonable(x):
    if isinstance(x, Decimal):
        return str(x)
    if is_dataclass(x) and not isinstance(x, type):
        return jsonable(asdict(x))
    if hasattr(x, "model_dump"):
        return jsonable(x.model_dump())
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, date):
        return x.isoformat()
    if isinstance(x, Enum):
        return x.value
    return x
