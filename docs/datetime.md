# Date, Datetime & Duration Helpers (`pyqi._dt` / `pyqi.dt`)

`pyqi.dt` (canonical module `pyqi._dt`) wraps stdlib `datetime`, `calendar`,
and `python-dateutil` for date/datetime parsing, business-day and weekday
navigation, relative date computation, strftime formatting, Excel serial dates,
and minute/second duration conversions.

## Import surface

```python
from pyqi import dt

# Submodule namespaces on `pyqi.dt`:
#   dt.Date      -> pyqi._dt._date
#   dt.Datetime  -> pyqi._dt._datetime
#   dt.Minutes   -> pyqi._dt._minutes
#   dt.Seconds   -> pyqi._dt._seconds
#
# Direct exports on `pyqi.dt`:
#   Constants:  Weekday, MONTH_NAMES, MONTH_ABBREVS, EXCEL_EPOCH, EXCEL_1904_EPOCH
#   Format:     FormatCode, FormatString, FORMAT_STRINGS, resolve_date_code,
#               can_format, resolve_optional_date_code, matches_format
#   Types:      DateValue, ComputeDateOptions, ComputeDateOptionsDict
#   Tools:      last_n_business_days_of_month
#   Aliases:    resolve_date, today, date_from, date_to, compute_date,
#               resolve_datetime, now, isostamp, datetime_from, datetime_to,
#               seconds_from, seconds_to, minutes_from, minutes_to
```

Functions such as `offset_business_day`, `previous_business_day`,
`next_business_day`, `last_day_of_month`, `previous_weekday`, `next_weekday`,
and `parse` live under `dt.Date` (and `dt.Datetime` for datetime `parse` /
`strftime` / `strptime`), not directly on `pyqi.dt`.

---

## Constants & Types (`_dt/constants.py`, `_dt/types.py`)

Sources: [`src/pyqi/_dt/constants.py`](../src/pyqi/_dt/constants.py), [`src/pyqi/_dt/types.py`](../src/pyqi/_dt/types.py).

- `Weekday(BaseIntEnum)`: `MONDAY = 0` .. `SUNDAY = 6` (matches `date.weekday()`).
- `MONTH_NAMES: list[str]`: `['January', ..., 'December']` (0-indexed).
- `MONTH_ABBREVS: list[str]`: `['Jan', ..., 'Dec']` (0-indexed).
- `EXCEL_EPOCH = datetime(1899, 12, 30)` (Windows 1900 date system).
- `EXCEL_1904_EPOCH = datetime(1904, 1, 1)` (Mac/1904 date system).
- `DateValue = dt.date | dt.datetime | str`.

```python
class ComputeDateOptionsDict(TypedDict, total=False):
    anchor: NotRequired[str]
    year_offset: NotRequired[int]
    month_offset: NotRequired[int]
    day_offset: NotRequired[int]
    year: NotRequired[int]
    month: NotRequired[int | str]
    day: NotRequired[int | Literal["first", "last"]]

@dataclass
class ComputeDateOptions(Json.Serial[ComputeDateOptionsDict]):
    anchor: dt.date | None = None
    year_offset: int = 0
    month_offset: int = 0
    day_offset: int = 0
    year: int | None = None
    month: int | str | None = None
    day: int | Literal["first", "last"] | None = None

    @classmethod
    def from_dict(cls, data: ComputeDateOptionsDict | dict[str, Any], /) -> Self: ...
```

- `ComputeDateOptions.from_dict` parses `data["anchor"]` via `dateutil.parser.parse(...).date()` (returning a `dt.date`, wrapping errors in `RuntimeError`).

---

## Date Helpers (`pyqi._dt._date` / `dt.Date`)

Source: [`src/pyqi/_dt/_date.py`](../src/pyqi/_dt/_date.py).

### Parsing, resolving, and conversion

```python
dt.Date.today() -> dt.date                                         # also dt.today
dt.Date.strftime(d: dt.date, fmt: str, /) -> str
dt.Date.strptime(s: str, fmt: str | None = None, /) -> dt.date
dt.Date.parse(date_str: str, /, parserinfo: parser.parserinfo | None = None, **kwargs) -> dt.date
dt.Date.resolve(d: DateValue, /, strict: bool = False) -> dt.date | None  # also dt.resolve_date
```

`dt.Date.From` (aliased `dt.date_from`):
- `From.datetime(_dt: dt.datetime, /) -> dt.date`
- `From.string(s: str, fmt: str | None = None, /, year: int | None = None, month: int | None = None, day: int | None = None) -> dt.date`
- `From.pathstem(s: str | Path, fmt: str | None = None, /, get_date_part: Callable[[str], str] = lambda s: s[:10]) -> dt.date`
- `From.parts(year: int, month: int, day: int) -> dt.date`

`dt.Date.To` (aliased `dt.date_to`):
- `To.datetime(d: dt.date, /, hour=None, minute=None, second=None, microsecond=None, tzinfo: ZoneInfo | None = None) -> dt.datetime` (falsy time parts default to `0`)
- `To.string(d: dt.date, fmt: str, /) -> str`

### Business days, weekdays, and date computation

```python
dt.Date.offset_business_day(
    ref: DateValue | None = None,
    days: int = 1,
    holidays: Collection[DateValue] | None = None,
) -> dt.date

dt.Date.previous_business_day(ref: DateValue | None = None, holidays: Collection[DateValue] | None = None) -> dt.date
dt.Date.next_business_day(ref: DateValue | None = None, holidays: Collection[DateValue] | None = None) -> dt.date
dt.Date.last_day_of_month(year: int, month: int) -> dt.date

dt.Date.compute_date(   # also dt.compute_date
    options: ComputeDateOptions | None = None,
    *,
    anchor: DateValue | None = None,
    year_offset: int = 0,
    month_offset: int = 0,
    day_offset: int = 0,
    year: int | None = None,
    month: int | str | None = None,
    day: int | Literal["first", "last"] | None = None,
) -> dt.date

dt.Date.previous_weekday(ref: DateValue | None, weekday: Weekday, allow_same_day: bool = True) -> dt.date
dt.Date.next_weekday(ref: DateValue | None, weekday: Weekday, allow_same_day: bool = True) -> dt.date
```

### Behavior & notes for `_dt/_date.py`

1. **`parse()` and `resolve()` always return `datetime.date`:**
   `parse()` calls `dateutil.parser.parse(...).date()`, so `dt.Date.parse`, `dt.Date.resolve`, `dt.Date.strptime`, and `dt.Date.From.string` all return true `dt.date` instances. Mixing `str`, `dt.date`, and `dt.datetime` across `ref` and `holidays` in `offset_business_day` / `previous_business_day` / `next_business_day` works consistently.
2. **`previous_weekday` / `next_weekday`:**
   Both operate on `dt.date` and always return `dt.date`. When `ref` is already on `weekday`, `allow_same_day=True` returns `ref`'s date and `allow_same_day=False` rolls backward/forward 7 days.
3. **`From.pathstem`:**
   When given a `Path`, strips real file extensions via `.stem` while preserving dot-separated date directory/folder names (e.g., `Path("2026.03.15")`) where the path is a directory or has a numeric suffix. Raises `ValueError` on failure.
4. **`compute_date` order and overrides:**
   Applies `relativedelta(years=year_offset, months=month_offset) + timedelta(days=day_offset)` to `anchor` (default `today()`), then applies explicit `year`, `month`, and `day` (`"first"`, `"last"`, or `int`) overrides. String `month` accepts full English names (`"January"`..`"December"`) and 3-letter abbreviations (`"Jan"`..`"Dec"`), case-insensitively. When `day is None` and an explicit `year`/`month` override would overflow the target month (e.g., Jan 31 with `month=2`), the day is clamped to the month's last day (`Feb 28`); an explicit invalid `day` (e.g., `month=2, day=31`) or unrecognized string `day` raises `ValueError`. Passing `options` overrides all keyword arguments.

```python
from datetime import date
from pyqi import dt

# Last day of previous month relative to a fixed anchor
d = dt.compute_date(anchor=date(2026, 3, 15), month_offset=-1, day="last")
assert d == date(2026, 2, 28)

prev_biz = dt.Date.previous_business_day(date(2026, 7, 6), holidays={date(2026, 7, 3)})
assert prev_biz == date(2026, 7, 2)
```

---

## Datetime Helpers (`pyqi._dt._datetime` / `dt.Datetime`)

Source: [`src/pyqi/_dt/_datetime.py`](../src/pyqi/_dt/_datetime.py).

```python
dt.Datetime.now(tz: ZoneInfo | None = None, /) -> dt.datetime                 # also dt.now
dt.Datetime.strftime(d: dt.datetime, fmt: str, /) -> str
dt.Datetime.strptime(s: str, fmt: str | None = None, /) -> dt.datetime
dt.Datetime.parse(dt_str: str, /, parserinfo: parserinfo | None = None, **kwargs) -> dt.datetime
dt.Datetime.resolve(d: DateValue, /, strict: bool = False) -> dt.datetime | None  # also dt.resolve_datetime
dt.Datetime.isostamp(                                                          # also dt.isostamp
    include_time: bool = True,
    *,
    part_sep: Literal['.', '-', '_'] = '.',
    datetime_sep: Literal['T', ' '] = ' ',
    fs_compatible: bool = True,
) -> str
```

`dt.Datetime.From` (aliased `dt.datetime_from`):
- `From.date(v: dt.date, /, hour=0, minute=0, second=0, microsecond=0) -> dt.datetime`
- `From.string(v: str, /, fmt: str | None = None, year=None, month=None, day=None) -> dt.datetime` (note: drops `tzinfo` from parsed string)
- `From.days_since_xl_epoch(v: int | float, /, *, use_1904_epoch: bool = False) -> dt.datetime`
  - Uses `EXCEL_EPOCH + timedelta(days=float(v + 1 if v < 60 else v))` for 1900 epoch (accounting for Excel's nonexistent 1900-02-29), or `EXCEL_1904_EPOCH + timedelta(days=float(v))` for 1904 epoch.

`dt.Datetime.To` (aliased `dt.datetime_to`):
- `To.date(_dt: dt.datetime, /) -> dt.date`
- `To.string(_dt: dt.datetime, fmt: str | None = None, /) -> str` (`strftime` if `fmt` is `str`, else `.isoformat()`)

- `resolve(..., strict=True)` wraps any parse/type error in `RuntimeError`; with `strict=False`, catches all exceptions and returns `None`.
- `isostamp()`: formats `datetime.now().isoformat(sep=datetime_sep)`, replacing `-` (and `:` when `fs_compatible=True`) with `part_sep`. Microseconds still use `.`.

---

## Formatting (`pyqi._dt._format`)

Source: [`src/pyqi/_dt/_format.py`](../src/pyqi/_dt/_format.py). Exported directly on `pyqi.dt`.

- `FormatCode(BaseStrEnum)`: strftime directive enum (`%B`, `%b`, `%m`, `%Y`, `%y`, `%V`, `%A`, `%a`, `%w`, `%u`, `%d`, `%j`, `%H`, `%I`, `%p`, `%z`, `%Z`, `%M`, `%S`, `%f`, `%c`, `%x`, `%X`, `%D`, `%F`, `%R`, `%T`, `%r`).
  - **Windows caveat:** POSIX compound directives (`%F`, `%D`, `%R`, `%T`, `%r`, `%V`, `%u`) can fail or behave differently under MSVC `strftime` on Windows; prefer explicit `%Y`, `%m`, `%d`, `%H`, `%M`, `%S`.
- `FormatString(BaseStrEnum)`:
  - `YMD_HYPHEN = "%Y-%m-%d"`, `YMD_DOT = "%Y.%m.%d"`, `YMD_NONE = "%Y%m%d"`, `YMD_TIME_HYPHEN = "%Y-%m-%d %H:%M:%S"`
  - `DT_STAMP = "%Y%m%dT%H%M%S"`
  - `MDY_SLASH = "%m/%d/%Y"`, `MDY_DOT = "%m.%d.%Y"`, `MDY_TIME_MERIDIAN_SLASH = "%m/%d/%Y %I:%M:%S %p"`
  - `MY_SLASH = "%m/%Y"`, `DMY_DOT = "%d.%m.%Y"`
  - `FormatString.ymd(date_sep: str = "-") -> str`: builds `"%Y-%m-%d"` from `FormatString.YMD_HYPHEN` and replaces `"-"` with `date_sep` (e.g., `FormatString.ymd(".")` -> `"%Y.%m.%d"`).
- `FORMAT_STRINGS: set[str]`: union of `FormatString.values()` and `FormatCode.values()`.
- `resolve_date_code(ref_date: date | datetime, *code: str | FormatCode) -> dict[str, str]`: maps each code to `ref_date.strftime(code)`; wraps errors in `RuntimeError`.
- `can_format(s: str, /) -> bool`: `True` if `s` is in `FORMAT_STRINGS` or contains any `FormatCode` value (case-sensitive).
- `resolve_optional_date_code(ref: date | datetime, s: str | FormatCode, /) -> str`: `ref.strftime(s)`.
- `matches_format(s: str, /, fmt: str | FormatString) -> bool`: returns `True` if `datetime.strptime(s, fmt)` succeeds, else `False`.

---

## Duration Conversions (`_dt/_minutes.py`, `_dt/_seconds.py`)

Sources: [`src/pyqi/_dt/_minutes.py`](../src/pyqi/_dt/_minutes.py), [`src/pyqi/_dt/_seconds.py`](../src/pyqi/_dt/_seconds.py).

### Minutes (`dt.Minutes.From` / `dt.minutes_from`, `dt.Minutes.To` / `dt.minutes_to`)

| Method | Signature | Behavior |
| --- | --- | --- |
| `From.seconds` | `(n: float \| int) -> float` | `n / 60` |
| `From.milliseconds` | `(n: float \| int) -> float` | `n / 60_000` |
| `From.minsecstr` | `(s: str, /) -> float` | Parses `"%M:%S"` or `"%M"` to fractional minutes. |
| `From.timestr` | `(s: str, /) -> float` | Parses `"%H:%M:%S"` or `"%H:%M:%S.%f"` to fractional minutes. |
| `To.seconds` | `(n: float \| int) -> float` | `n * 60` |
| `To.milliseconds` | `(n: float \| int) -> float` | `n * 60_000` |
| `To.minsecstr` | `(n: float \| int, /) -> str` | Formats non-negative fractional minutes as `"MM:SS"` (handles 60s rounding overflow). |
| `To.timestr` | `(n: float \| int, /) -> str` | Formats non-negative fractional minutes as `"HH:MM:SS"` or `"HH:MM:SS.mmm"` (3ms digits when fractional). |

### Seconds (`dt.Seconds.From` / `dt.seconds_from`, `dt.Seconds.To` / `dt.seconds_to`)

| Method | Signature | Behavior |
| --- | --- | --- |
| `From.hours` | `(n: float \| int, /) -> float` | `float(n) * 3600` |
| `From.minutes` | `(n: float \| int, /) -> float` | `float(n) * 60.0` |
| `From.microseconds` | `(n: float \| int, /) -> float` | `float(n) / 1_000_000` |
| `To.hours` | `(n: float, /) -> float` | `n / 3600.0` |
| `To.minutes` | `(n: float \| int, /) -> float` | `float(n) / 60.0` |
| `To.minsecstr` | `(n: float \| int, /) -> str` | Truncates `int(n)` and formats non-negative seconds as `"MM:SS"`. |

Caveat: `minsecstr` and `timestr` formatters assume non-negative inputs (`n >= 0`).

---

## Date Tools (`_dt/tools.py`)

Source: [`src/pyqi/_dt/tools.py`](../src/pyqi/_dt/tools.py). Exported directly on `pyqi.dt`.

```python
dt.last_n_business_days_of_month(
    ref: DateValue | None = None,
    num_days: int = 1,
    *,
    holidays: Collection[DateValue] | None = None,
    month: int | None = None,
    year: int | None = None,
) -> list[date]
```

- Returns the last `num_days` Monday–Friday dates (excluding `holidays`) in ascending chronological order.
- Validates `num_days` with `require.positive_integer` (`ValueError` if `<= 0` or non-int) and `1 <= month <= 12`.
- `year` and `month` independently override the corresponding component of `ref` (defaulting to `date.today()` when `ref is None`).
- `holidays` may mix `str`, `date`, and `datetime` values (all resolve to `dt.date`).
- Bounded to the target month: raises `ValueError` if `num_days` exceeds the number of non-holiday business days available in `(year, month)`.
