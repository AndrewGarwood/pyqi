"""
*`@file`* `_dt/_date.py`
"""
from __future__ import annotations
from pathlib import Path
import calendar
from collections.abc import Collection
import datetime as dt
from dateutil.relativedelta import relativedelta
from typing import (Literal, Callable, overload)
from zoneinfo import ZoneInfo
from dateutil import parser
from .constants import Weekday
from .types import DateValue, ComputeDateOptions
from lute import LogMsg
from .. import _array as Array


def _default_get_date_str(s: str, /) -> str: return s[:10]

def strftime(d: dt.date, fmt: str, /) -> str: return d.strftime(fmt)

def strptime(s: str, fmt: str | None=None, /) -> dt.date:
    return dt.datetime.strptime(s, fmt).date() if fmt else parse(s)

def today() -> dt.date: return dt.date.today()

@overload
def resolve(d: DateValue, /, strict: Literal[False] = False) -> dt.date | None: ...

@overload
def resolve(d: DateValue, /, strict: Literal[True]) -> dt.date: ...

@overload
def resolve(d: DateValue, /, strict: bool = False) -> dt.date | None: ...

def resolve(d: DateValue, /, strict: bool=False) -> dt.date | None:
    """
    *`@returns`*
    - `parse(d) if isinstance(d, str)`
    - `d.date() if isinstance(d, dt.datetime)`
    - `d if isinstance(d, dt.date)`
    - `else None`
    """
    result = (
        parse(d) if isinstance(d, str)
        else d.date() if isinstance(d, dt.datetime)
        else d if isinstance(d, dt.date)
        else None
    )
    if (result is None and strict):
        raise ValueError(LogMsg.bad_arg(
            d, "date_value", "Unable to resolve value to date", 
            dt.date, dt.datetime, str
            ))
    return result

def parse(date_str: str, /, parserinfo: parser.parserinfo | None=None, **kwargs) -> dt.date:
    try:
        return parser.parse(date_str, parserinfo=parserinfo, **kwargs).date()
    except Exception as e:
        raise ValueError(LogMsg.err(
            e,
            date_str=date_str,
            parserinfo=str(parserinfo),
            kwargs=str(kwargs)
        )) from e
        
class From():
    @staticmethod
    def datetime(_dt: dt.datetime, /) -> dt.date: # unnecessary, but for completeness
        return _dt.date()

    @staticmethod
    def string(
        s: str, 
        fmt: str | None=None, 
        /, 
        year: int | None=None, 
        month: int | None=None, 
        day: int | None=None
    ) -> dt.date:
        _date = (
            parse(s) if fmt is None 
            else dt.datetime.strptime(s, fmt).date()
        )
        return dt.date(
            year=year or _date.year,
            month=month or _date.month,
            day=day or _date.day
        )
    @staticmethod
    def pathstem(s: str | Path, fmt: str | None=None, /, get_date_part: Callable[[str], str]=_default_get_date_str) -> dt.date:
        original_value = s
        if isinstance(s, Path):
            # Preserve dot-separated date folder names (e.g. "2026.03.15") while stripping real file extensions.
            stem = s.name if (s.is_dir() or (s.suffix and s.suffix[1:].isdigit())) else s.stem
        else:
            stem = s
        date_part: str = "None"
        try:
            date_part = get_date_part(stem)
            return From.string(date_part, fmt)
        except Exception as e:
            raise ValueError(LogMsg.err(
                e,
                original_value=str(original_value),
                stem=stem,
                fmt=fmt,
                get_date_part=f"{str(get_date_part)=}, name={getattr(get_date_part, '__name__', type(get_date_part).__name__)}",
                date_part=date_part,
            )) from e

    @staticmethod
    def parts(year: int, month: int, day: int,):
        return dt.date(year=year, month=month, day=day)


class To():
    @staticmethod
    def datetime(
        d: dt.date, 
        /, 
        hour: int | None=None, 
        minute: int | None=None, 
        second: int | None=None, 
        microsecond: int | None=None, 
        tzinfo: ZoneInfo | None=None
    ):
        return dt.datetime(
            d.year, 
            d.month, 
            d.day, 
            hour=hour or 0, 
            minute=minute or 0, 
            second=second or 0, 
            microsecond=microsecond or 0,
            tzinfo=tzinfo
        )
    
    @staticmethod
    def string(d: dt.date, fmt: str, /):
        return d.strftime(fmt)


# TODO: make default set of holidays read in from file...
def offset_business_day(
    anchor: DateValue | None = None,
    days: int = 1,
    holidays: Collection[DateValue] | None = None,
) -> dt.date:
    """
    Offset `anchor` by a signed number of business days.

    Business days are Monday-Friday, excluding dates supplied in
    `holidays`. The reference date is not counted as an offset day.

    Args:
        anchor:
            Reference date. If a datetime is supplied, its date component
            is used. Defaults to today's date.
        days:
            Signed number of business days by which to offset `anchor`.

            - Positive values move forward.
            - Negative values move backward.
            - Zero returns `anchor` unchanged.
        holidays:
            Optional collection of dates that should not be considered
            business days.

    Returns:
        The date obtained after moving by `days` business days.

    Examples:
        >>> offset_business_day(dt.date(2026, 8, 7), days=1)
        datetime.date(2026, 8, 10)

        >>> offset_business_day(dt.date(2026, 8, 10), days=-1)
        datetime.date(2026, 8, 7)

        >>> offset_business_day(dt.date(2026, 8, 7), days=3)
        datetime.date(2026, 8, 12)

        >>> offset_business_day(
        ...     dt.date(2026, 7, 2),
        ...     days=1,
        ...     holidays={dt.date(2026, 7, 3)},
        ... )
        datetime.date(2026, 7, 6)

        >>> offset_business_day(dt.datetime(2026, 8, 7, 15, 30), days=0)
        datetime.date(2026, 8, 7)
    """

    if not isinstance(days, int):
        raise TypeError(LogMsg(
            f"days must be an integer, got {type(days).__name__}"
        ))
    ref_date = resolve(anchor) if anchor else today()
    if not isinstance(ref_date, dt.date):
        raise TypeError(LogMsg(
            f"ref must be a date, datetime, valid date str, or None, "
            f"{anchor=} resolved to {type(ref_date).__name__} = {ref_date}"
        ))

    if days == 0: return ref_date
    
    _holidays: list[dt.date] = (
        Array.filter_map(list(holidays), resolve)
        if holidays is not None 
        else []
    )
    holiday_set = set(_holidays)
    step = 1 if days > 0 else -1
    delta = dt.timedelta(days=step)

    candidate = ref_date
    remaining = abs(days)

    while remaining:
        candidate += delta
        if candidate.weekday() < 5 and candidate not in holiday_set:
            remaining -= 1

    return candidate


def previous_business_day(
    anchor: DateValue | None = None,
    holidays: Collection[DateValue] | None = None,
) -> dt.date:
    """
    Return the business day immediately preceding `ref`

    Business days are Monday-Friday excluding any dates supplied in `holidays`

    Args:
        ref:
            Reference date. Defaults to today's date.
        holidays:
            Optional collection of holiday dates that should not
            be considered business days.

    Returns:
        The previous business day.

    Examples:
        >>> previous_business_day(date(2026, 8, 10)) # Monday August 10th, 2026
        date(2026, 8, 7) # Friday August 7th, 2026

        >>> previous_business_day(
        ...     date(2026, 7, 6),
        ...     holidays={date(2026, 7, 3)},
        ... )
        date(2026, 7, 2)
    """
    return offset_business_day(anchor, days=-1, holidays=holidays)


def next_business_day(
    anchor: DateValue | None = None,
    holidays: Collection[DateValue] | None = None,
) -> dt.date:
    return offset_business_day(anchor, days=1, holidays=holidays)


def last_day_of_month(year: int, month: int) -> dt.date:
    if month == 12:
        next_month = dt.date(year + 1, 1, 1)
    else:
        next_month = dt.date(year, month + 1, 1)
    return next_month - dt.timedelta(days=1)


@overload
def compute_date(options: ComputeDateOptions) -> dt.date: ...

@overload
def compute_date(
    *,
    anchor: DateValue | None = None,
    year_offset: int = 0,
    month_offset: int = 0,
    day_offset: int = 0,
    year: int | None=None,
    month: int | str | None = None,
    day: int | Literal["first", "last"] | None = None,
) -> dt.date: ...

def _resolve_month(month: int | str) -> int:
    if isinstance(month, str):
        cap = month.strip().capitalize()
        if cap in calendar.month_name[1:]:
            return list(calendar.month_name).index(cap)
        if cap in calendar.month_abbr[1:]:
            return list(calendar.month_abbr).index(cap)
        raise ValueError(LogMsg.bad_arg(
            month,
            "month",
            "Unknown month name or abbreviation",
            "1..12",
            "January..December",
            "Jan..Dec",
        ))
    return month


def compute_date(
    options: ComputeDateOptions | None=None,
    *,
    anchor: DateValue | None = None,
    year_offset: int = 0,
    month_offset: int = 0,
    day_offset: int = 0,
    year: int | None=None,
    month: int | str | None = None,
    day: int | Literal["first", "last"] | None = None,
) -> dt.date:
    """
    Generic date computation.

    - `anchor:` base reference date (default today)
    - `year_offset:` shift years
    - `month_offset:` shift months
    - `day_offset:` shift days
    - `year:` override year (optional)
    - `month:` override month (int 1..12, full English name, or 3-letter abbreviation)
    - `day:`
        - `int` -> fixed day
        - `"first"` -> first day of period
        - `"last"` -> last day of period
        - `None` -> keep computed day (clamped to target month's last day if `year`/`month` override makes it overflow)

    Examples:
    ```
        compute_date(day_offset=-1)           # yesterday
        compute_date(month_offset=-1)         # same day last month
        compute_date(year_offset=-1)          # same day last year
        compute_date(month="January", day=1)  # Jan 1 current year
    ```
    """
    if options is not None:
        anchor = options.anchor
        year_offset = options.year_offset
        month_offset = options.month_offset
        day_offset = options.day_offset
        year = options.year
        month = options.month
        day = options.day

    base = resolve(anchor, strict=True) if anchor else today()
    
    result = (
        base
        + relativedelta(years=year_offset, months=month_offset)
        + dt.timedelta(days=day_offset)
    )
    resolved_year = result.year if year is None else year
    resolved_month = result.month if month is None else _resolve_month(month)

    if isinstance(day, int) and not isinstance(day, bool):
        return dt.date(resolved_year, resolved_month, day)
    if isinstance(day, str):
        day_norm = day.strip().lower()
        if day_norm == "first":
            return dt.date(resolved_year, resolved_month, 1)
        if day_norm == "last":
            return last_day_of_month(resolved_year, resolved_month)
        raise ValueError(LogMsg.bad_arg(
            day, "day", "Unsupported day specification", int, "Literal['first', 'last']"
        ))
    max_day = calendar.monthrange(resolved_year, resolved_month)[1]
    return dt.date(resolved_year, resolved_month, min(result.day, max_day))



def previous_weekday(
    anchor: DateValue | None,
    weekday: Weekday,
    allow_same_day: bool = True,
) -> dt.date:
    """
    ex: get most recent Friday when `ref = date(2026, 5, 14)` (a Thursday)
    ref is Thursday -> previous Friday is May 8th, 2026

    Note: term "weekday" includes Saturday and Sunday (Mon=0..Sun=6).
    """
    if not (Weekday.MONDAY <= weekday <= Weekday.SUNDAY):
        raise ValueError(f"weekday must be in range 0..6 (Mon=0..Sun=6); got {weekday}")
    ref_date = resolve(anchor, strict=True) if anchor is not None else today()

    delta = (ref_date.weekday() - weekday) % 7
    if delta == 0 and not allow_same_day:
        delta = 7
    return ref_date - dt.timedelta(days=delta)


def next_weekday(
    anchor: DateValue | None,
    weekday: Weekday,
    allow_same_day: bool = True,
) -> dt.date:
    """
    Return the next soonest occurrence of `weekday` (Mon=0..Sun=6).
    - If `allow_same_day=True` and `ref` falls on `weekday`, returns `ref`'s date.
    - If `allow_same_day=False` and `ref` falls on `weekday`, rolls forward 7 days.
    """
    if not (Weekday.MONDAY <= weekday <= Weekday.SUNDAY):
        raise ValueError(f"weekday must be in range 0..6 (Mon=0..Sun=6); got {weekday}")
    ref_date = resolve(anchor, strict=True) if anchor is not None else today()

    days_ahead = (weekday - ref_date.weekday()) % 7
    if days_ahead == 0 and not allow_same_day:
        days_ahead = 7
    return ref_date + dt.timedelta(days=days_ahead)

