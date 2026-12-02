"""
*`@file`* `_dt/tools`
"""

from .types import DateValue
from collections.abc import Collection
import calendar
from datetime import (datetime, timedelta, date)
from dateutil.relativedelta import relativedelta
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
    ref = resolve(ref, strict=True) if ref is not None else date.today()
    holiday_set: set[date] = (
        set(resolve(x, strict=True) for x in holidays) 
        if holidays 
        else set()
    )
    if month is not None:
        if not 1 <= month <= 12:
            raise ValueError("[last_n_business_days_of_month()] month must be between 1 and 12")
        if year is None: 
            year = date.today().year
    else:
        month = ref.month
        year = ref.year

    last_day = date( 
        year, 
        month, 
        calendar.monthrange(year, month)[1]
    )
    business_days: list[date] = []
    current = last_day
    while len(business_days) < num_days:
        is_business_day = current.weekday() < 5 and current not in holiday_set
        if is_business_day:
            business_days.append(current)
        current -= timedelta(days=1)
    return business_days[::-1]


__all__ = export(last_n_business_days_of_month)    