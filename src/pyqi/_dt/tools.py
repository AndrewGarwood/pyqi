"""
*`@file`* `_dt/tools`
"""

from .types import DateValue
from collections.abc import Collection
import calendar
from datetime import (timedelta, date)
from pyqi.utils.module import export
from pyqi.validation import require
from ._date import resolve

def last_n_business_days_of_month(
    ref: DateValue | None=None,
    num_days: int=1,
    *,
    holidays: Collection[DateValue] | None = None,
    month: int | None = None,
    year: int | None = None
) -> list[date]:
    require.positive_integer(
        num_days, 
        f"{last_n_business_days_of_month.__name__}(..., <num_days>, ...)"
    )
    ref_date = resolve(ref, strict=True) if ref is not None else date.today()
    holiday_set: set[date] = (
        set(resolve(x, strict=True) for x in holidays) 
        if holidays 
        else set()
    )
    target_year = ref_date.year if year is None else year
    target_month = ref_date.month if month is None else month
    if not 1 <= target_month <= 12:
        raise ValueError("[last_n_business_days_of_month()] month must be between 1 and 12")

    last_day = date(
        target_year,
        target_month,
        calendar.monthrange(target_year, target_month)[1],
    )
    business_days: list[date] = []
    current = last_day
    while len(business_days) < num_days and current.month == target_month:
        is_business_day = current.weekday() < 5 and current not in holiday_set
        if is_business_day:
            business_days.append(current)
        current -= timedelta(days=1)
    if len(business_days) < num_days:
        raise ValueError(
            f"[last_n_business_days_of_month()] Requested {num_days} business days, "
            f"but {target_year}-{target_month:02d} only has {len(business_days)}"
        )
    return business_days[::-1]


__all__ = export(last_n_business_days_of_month)