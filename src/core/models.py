from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, model_validator


class BondType(str, Enum):
    FIXED = "fixed"
    FLOATING = "floating"
    ZERO = "zero"


class DayCount(str, Enum):
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"
    ACT_360 = "ACT/360"
    ACT_365 = "ACT/365"
    THIRTY_360 = "30/360"


class Bond(BaseModel):
    bond_id: str
    bond_type: BondType = BondType.FIXED
    face_value: Decimal = Field(default=Decimal("1000"), gt=0)
    coupon_rate: Decimal = Field(default=Decimal("0"), ge=0)  # annual, 0.05 = 5%
    spread: Decimal = Decimal("0")  # floating: coupon = reference_rate + spread
    reference_rate: Optional[Decimal] = None  # floating: current fixing (flat projection)
    currency: str = "USD"
    issue_date: date
    settlement_date: Optional[date] = None
    maturity_date: date
    portfolio: Optional[str] = None
    coupon_frequency: int = 2
    day_count: DayCount = DayCount.ACT_ACT_ICMA

    @model_validator(mode="after")
    def _check(self):
        if self.coupon_frequency not in (1, 2, 4, 12):
            raise ValueError("coupon_frequency must be 1, 2, 4 or 12")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity must be after issue")
        if self.bond_type == BondType.FLOATING and self.reference_rate is None:
            raise ValueError("floating bond requires reference_rate")
        return self

    @property
    def effective_coupon(self) -> Decimal:
        if self.bond_type == BondType.ZERO:
            return Decimal("0")
        if self.bond_type == BondType.FLOATING:
            return self.reference_rate + self.spread
        return self.coupon_rate
