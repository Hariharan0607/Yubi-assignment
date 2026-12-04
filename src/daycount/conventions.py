"""Day count conventions. All year fractions are Decimal."""
import calendar
from datetime import date
from decimal import Decimal
from src.core.models import DayCount


def days_30_360(d1: date, d2: date) -> int:
    """Bond-basis 30/360 with February month-end handling."""
    dd1, dd2 = d1.day, d2.day
    last1 = d1.day == calendar.monthrange(d1.year, d1.month)[1]
    last2 = d2.day == calendar.monthrange(d2.year, d2.month)[1]
    if d1.month == 2 and last1 and d2.month == 2 and last2:
        dd2 = 30
    if d1.month == 2 and last1:
        dd1 = 30
    if dd2 == 31 and dd1 >= 30:
        dd2 = 30
    if dd1 == 31:
        dd1 = 30
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)


def _act_act_isda(d1: date, d2: date) -> Decimal:
    if d2 < d1:
        return -_act_act_isda(d2, d1)
    total = Decimal(0)
    for y in range(d1.year, d2.year + 1):
        start, end = max(d1, date(y, 1, 1)), min(d2, date(y + 1, 1, 1))
        if end > start:
            total += Decimal((end - start).days) / Decimal(366 if calendar.isleap(y) else 365)
    return total


def year_fraction(d1: date, d2: date, conv: DayCount, period_start: date | None = None,
                  period_end: date | None = None, frequency: int = 2) -> Decimal:
    """ACT/ACT ICMA needs the reference coupon period."""
    days = Decimal((d2 - d1).days)
    if conv == DayCount.ACT_360:
        return days / 360
    if conv == DayCount.ACT_365:
        return days / 365
    if conv == DayCount.THIRTY_360:
        return Decimal(days_30_360(d1, d2)) / 360
    if conv == DayCount.ACT_ACT_ISDA:
        return _act_act_isda(d1, d2)
    if conv == DayCount.ACT_ACT_ICMA:
        if period_start is None or period_end is None:
            raise ValueError("ICMA needs reference period")
        return days / (Decimal((period_end - period_start).days) * frequency)
    raise ValueError(conv)
