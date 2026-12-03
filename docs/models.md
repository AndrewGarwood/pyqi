# Models (`pyqi.models`)

`pyqi.models` provides reusable data structures, enum base classes, callable
registries, concurrency/timing primitives, CSV/spreadsheet metadata, and
serializable filter/sort/update specifications.

All symbols exported by `pyqi.models.__all__` (via star-imports in
[`src/pyqi/models/__init__.py`](../src/pyqi/models/__init__.py)) are also
re-exported at top-level `pyqi`, **except** symbols omitted from individual
submodule `__all__` lists (noted explicitly below).

## Import surface

```python
# Top-level re-exports (equivalent to `from pyqi.models import ...`):
from pyqi import (
    # _result
    Result,
    # _retry
    RetryOptions, RetryOptionsDict,
    # _flow
    Flow, StageTransition,
    # _registry
    Registry, TypedRegistry, CallableRegistry,
    # _lock_manager
    LockManager,
    # _telemetry
    Telemetry,
    # _enum
    MetaEnum, BaseStrEnum, BaseIntEnum,
    # _sort
    SortOrder, SortOptions, SortOptionsDict,
    # _update
    UpdateManifest, UpdateManifestDict,
    # _csv (also aliased as `pyqi.Csv`)
    Csv, Delimiter, get_header_length,
    # _spreadsheet
    SpreadsheetMeta, SpreadsheetFileExt,
    # _filter
    NumberOperator, Operator,
    FilterDict, Filter, is_filter_dict,
    LogicalOperator, FilterGroupDict, FilterGroup,
)

# Submodule-only imports (NOT in __all__ / NOT re-exported at top level):
from pyqi.models._registry import (
    RegistryError, DuplicateRegistrationError, RegistryKeyError, RegistryCallError,
)
```

---

## `Result[T]` (`models/_result.py`)

Source: [`src/pyqi/models/_result.py`](../src/pyqi/models/_result.py).
Import: `from pyqi import Result` or `from pyqi.models import Result`.

```python
class Result(Generic[T]):
    source: str
    success: bool
    message: str | None
    data: T | None
    error: BaseException | object | None = None
    notes: list[Any]
    kwargs: dict[str, Any]

    def __init__(
        self,
        source: str | HasDunderName | None = None,
        data: T | None = None,
        success: bool | None = None,
        message: str | LogMsg | None = None,
        error: BaseException | object | None = None,
        **kwargs,
    ) -> None: ...

    def add_note(self, *note: Any) -> None: ...
    def to_dict(self) -> dict[str, Any]: ...
    def __str__(self) -> str: ...

    @classmethod
    def ok(
        cls,
        source: str | HasDunderName,
        /,
        data: T | None = None,
        message: str | LogMsg | None = None,
        **kwargs,
    ) -> Result[T]: ...

    @classmethod
    def fail(
        cls,
        source: str | HasDunderName,
        /,
        message: str | LogMsg | None = None,
        error: Exception | None = None,
        data: T | None = None,
        **kwargs,
    ) -> Result[T]: ...
```

### Behavior & notes

- `source`: if `str`, used verbatim; else `source.__name__` if truthy; else `"[Result]"`.
- `success`: when `success` is omitted/`None`, inferred as `True` iff `data is not None and not bool(error)`, else `False`.
- `message`: accepts `str`, `LogMsg`, or `None`.
- `to_dict()` preserves falsy non-`None` payloads (`0`, `False`, `""`, `[]`, `{}`) and serializes `data`, `notes`, and `kwargs` via `Json.serialize(...)` (falling back to `str(...)` for arbitrary live objects).
- `Result` implements `to_dict()` (satisfying `Json.SupportsToDict`) rather than inheriting from `Json.Serial`, since live generic payloads and exceptions cannot be round-tripped via `from_dict()`. `__str__` uses `json.dumps(..., ensure_ascii=False, default=str)` so logging never raises `TypeError`.

```python
from lute import LogMsg
from pyqi import Result

def load_count() -> Result[int]:
    return Result.ok(load_count, data=42, message=LogMsg("Loaded rows"))

res = load_count()
res.add_note("source=cache")
assert res.success and res.data == 42 and res.source == "load_count"
```

---

## `RetryOptions` (`models/_retry.py`)

Source: [`src/pyqi/models/_retry.py`](../src/pyqi/models/_retry.py).
Import: `from pyqi import RetryOptions, RetryOptionsDict`.

```python
class RetryOptionsDict(TypedDict, total=False):
    timeout: float
    delay: float
    max_attempts: int

@dataclass(slots=True)
class RetryOptions(Serial[RetryOptionsDict]):
    timeout: float        # default 120.0 (seconds); validated > 0
    delay: float          # default 5.0 (seconds); validated > 0
    max_attempts: int     # default 3; validated int > 0

    def __init__(
        self,
        timeout: float = 120.0,
        delay: float = 5.0,
        max_attempts: int = 3,
    ) -> None: ...

    @classmethod
    def from_dict(cls, data: RetryOptionsDict | dict[str, Any]) -> Self: ...
```

### Behavior & caveats

- Validation uses `require.positive_number` for `timeout`/`delay` and `require.positive_integer` for `max_attempts`, raising `ValueError` on invalid values (including `bool` or non-numeric types).
- `slots=True` is fully compatible with `Serial`'s `cached_keys`, `__cls_name__`, and `__attr_label__`.

```python
from pyqi import RetryOptions

opts = RetryOptions.from_dict({"timeout": 30.0, "max_attempts": 5})
assert opts.delay == 5.0
```

---

## `Flow` and `StageTransition` (`models/_flow.py`)

Source: [`src/pyqi/models/_flow.py`](../src/pyqi/models/_flow.py).
Import: `from pyqi import Flow, StageTransition`.

```python
StageT = TypeVar("StageT", bound=StrEnum)

@dataclass(frozen=True, slots=True)
class StageTransition(Generic[StageT]):
    previous: StageT
    current: StageT
    changed_at: datetime

class Flow(Generic[StageT]):
    ...  # Placeholder stub — no attributes or methods implemented yet
```

- `StageTransition` is an immutable record of a state transition between `StrEnum` stages.
- `Flow` is currently an empty placeholder class.

---

## Registries (`models/_registry.py`)

Source: [`src/pyqi/models/_registry.py`](../src/pyqi/models/_registry.py).
Import: `from pyqi import Registry, TypedRegistry, CallableRegistry`.
Exceptions (submodule-only): `from pyqi.models._registry import RegistryError, DuplicateRegistrationError, RegistryKeyError, RegistryCallError`.

Three generic enum-keyed callable registries (`K = TypeVar("K", bound=StrEnum)`):

| Class | Generic params | Intended callable typing | `normalize_key` default |
| --- | --- | --- | --- |
| `Registry` | `[K, R]` | Callables with arbitrary args returning `R` | `enum_type.resolve` if `issubclass(enum_type, BaseStrEnum)`, else `RuntimeError` |
| `TypedRegistry` | `[K, P, R]` | Callables sharing exact `ParamSpec` `P` and return `R` | **Required** keyword-only argument (no default) |
| `CallableRegistry` | `[K, F]` | Callables conforming to callable `Protocol` `F` | `enum_type.resolve` if `issubclass(enum_type, BaseStrEnum)`, else `RuntimeError` |

### Constructors and methods

```python
Registry(enum_type: type[K], normalize_key: Callable[[K | str], K] | None = None, name: str | None = None)
TypedRegistry(enum_type: type[K], *, normalize_key: Callable[[K | str], K], name: str | None = None)
CallableRegistry(enum_type: type[K], *, normalize_key: Callable[[K | str], K] | None = None, name: str | None = None)
```

Common interface across all three:

| Member | Behavior / Notes |
| --- | --- |
| `.name` / `.enum_type` | Read-only properties (`name` defaults to `f"{cls}<{enum_type.__name__}>"`). |
| `.normalize_key(key)` | Calls normalizer; converts `KeyError`/`TypeError`/`ValueError` to `RegistryKeyError`. |
| `.register(key, *, replace=False)` | Decorator returning the original callable. Raises `DuplicateRegistrationError` if already registered and `replace=False`. `Registry` allows `key` as keyword; `TypedRegistry`/`CallableRegistry` make `key` positional-only. |
| `.add(key, function, *, replace=False)` | Non-decorator registration. **Difference:** `Registry.add` returns `None`; `TypedRegistry.add` and `CallableRegistry.add` return `function`. |
| `.get(key)` / `reg[key]` | Returns registered callable or raises `RegistryKeyError`. |
| `.call(key, /, *args, **kwargs)` | Invokes registered callable; wraps any raised `Exception` in `RegistryCallError` (`from e`). For `CallableRegistry`, prefer `reg.get(key)(...)` for full static type checking. |
| `.unregister(key)` / `.pop(key)` | Removes and returns callable or raises `RegistryKeyError`. |
| `.is_registered(key)` | Present on `Registry`, `TypedRegistry`, and `CallableRegistry` (equivalent to `key in reg`). |
| `.as_mapping()` | Returns a live read-only `MappingProxyType` view of `_functions`. |
| `.keys()`, `.values()`, `.items()`, `len()`, `iter()`, `in` | Dict-like views and membership (`in` normalizes `key` and returns `False` on `RegistryKeyError`). |

### Exception hierarchy

- `RegistryError(Exception)`
  - `DuplicateRegistrationError(RegistryError)`
  - `RegistryKeyError(RegistryError, KeyError)` (catches as either `RegistryKeyError` or `KeyError`)
  - `RegistryCallError(RegistryError)`
- All four exception classes are exported on `pyqi`, `pyqi.models`, and `pyqi.models._registry`.
- All three registry classes validate `callable(function)` at registration time (`TypeError` otherwise) and embed the underlying exception message via `LogMsg.err` inside `RegistryCallError` (with `__cause__` chained).

```python
from pyqi import BaseStrEnum, CallableRegistry
from pyqi.models._registry import RegistryKeyError
from typing import Protocol

class Op(BaseStrEnum):
    ADD = "add"
    SUB = "sub"

class BinOp(Protocol):
    def __call__(self, a: int, b: int) -> int: ...

OPS: CallableRegistry[Op, BinOp] = CallableRegistry(Op)

@OPS.register(Op.ADD)
def add(a: int, b: int) -> int:
    return a + b

assert OPS.get("add")(2, 3) == 5
```

---

## `LockManager` (`models/_lock_manager.py`)

Source: [`src/pyqi/models/_lock_manager.py`](../src/pyqi/models/_lock_manager.py).
Import: `from pyqi import LockManager`.

```python
class LockManager:
    name: str
    log: logging.Logger  # lute.get_logger(name)

    def __init__(self, name: str = "LockManager") -> None: ...
    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool: ...
    def release(self) -> None: ...
    def claim_handle(self, handle: int, /) -> bool: ...
    def release_handle(self, handle: int, /) -> None: ...

    @contextmanager
    def engage_lock(
        self,
        *,
        blocking: bool = True,
        timeout: float = -1,
        sleep: float = 0,
        verbose: bool = False,
    ) -> Iterator[None]: ...
```

### Behavior & notes

- Backed by a `threading.RLock` (re-entrant on the same thread) and an internal `set[int]` of claimed handles.
- `claim_handle(handle)` atomically returns `True` and records `handle` if unclaimed, or `False` if already claimed. `release_handle(handle)` discards it without error if absent.
- `engage_lock` checks `self.acquire(blocking=blocking, timeout=timeout)`; if acquisition fails (e.g., `blocking=False` or `timeout` expires while another thread holds the lock), it raises `TimeoutError` without yielding or releasing.
- When `sleep > 0`, `time.sleep(sleep)` executes **while holding the lock** before yielding.

```python
from pyqi import LockManager

locks = LockManager("worker")
if locks.claim_handle(1001):
    try:
        with locks.engage_lock():
            pass
    finally:
        locks.release_handle(1001)
```

---

## `Telemetry` (`models/_telemetry.py`)

Source: [`src/pyqi/models/_telemetry.py`](../src/pyqi/models/_telemetry.py).
Import: `from pyqi import Telemetry`.

```python
@dataclass(slots=True)
class Telemetry:
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def reset(self) -> None: ...

    @property
    def started_at(self) -> datetime: ...     # raises RuntimeError if not started
    @property
    def ended_at(self) -> datetime: ...       # raises RuntimeError if not stopped
    @property
    def running(self) -> bool: ...            # started and not yet stopped
    @property
    def elapsed(self) -> float | None: ...    # seconds via time.monotonic(); None if not started

    def to_dict(self) -> dict[str, Any]: ...  # {"started_at": iso|None, "ended_at": iso|None, "elapsed": float|None}
    def __str__(self) -> str: ...             # json.dumps(self.to_dict(), indent=4)
```

### Behavior & caveats

- `start()` records `datetime.now()` and `time.monotonic()`; calling `start()` again without `reset()` raises `RuntimeError` (even after `stop()`).
- `stop()` raises `RuntimeError` if `start()` was never called; subsequent calls to `stop()` are no-ops and preserve the first stop timestamp.
- `elapsed` returns live elapsed seconds while running and frozen elapsed seconds after `stop()`.

```python
from pyqi import Telemetry

t = Telemetry()
t.start()
# ... work ...
t.stop()
summary = t.to_dict()
```

---

## Enum Base Classes (`models/_enum.py`)

Source: [`src/pyqi/models/_enum.py`](../src/pyqi/models/_enum.py).
Import: `from pyqi import MetaEnum, BaseStrEnum, BaseIntEnum`.

### `MetaEnum[ValueT, MetaT]`

Extends `Generic[ValueT, MetaT], Enum` (`ValueT` bound to `str | int`). Declare members as `MEMBER = (value, metadata)`; `.value` becomes `value` and `.meta` holds `metadata`.

Class methods:
- `from_value(value, /) -> Self` (delegates to `cls(value)`, raises `ValueError` if missing)
- `try_from_value(value, /) -> Self | None`
- `members() -> tuple[Self, ...]`
- `names() -> tuple[str, ...]` and alias `keys() -> tuple[str, ...]`
- `contains(key: str) -> bool` — checks **member names** (`key in cls.__members__`), not values
- `values() -> tuple[ValueT, ...]`
- `meta_values() -> tuple[MetaT, ...]`
- `items() -> tuple[tuple[str, Self], ...]`
- `value_items() -> tuple[tuple[str, ValueT], ...]`
- `meta_items() -> tuple[tuple[str, MetaT], ...]`
- `full_items() -> tuple[tuple[str, ValueT, MetaT], ...]`

Note: `MetaEnum` does not implement `resolve` / `try_resolve` / `can_resolve`.

### `BaseStrEnum` and `BaseIntEnum`

Extend stdlib `StrEnum` and `IntEnum`, respectively, with `@functools.cache` on `members()`, `names()`, `keys()`, and `values(unique: bool = True)`.

| Method | `BaseStrEnum` | `BaseIntEnum` |
| --- | --- | --- |
| `members()`, `names()`, `keys()` | Cached tuples | Cached tuples |
| `values(unique=True)` | Cached `tuple[str, ...]` | Cached `tuple[int, ...]` |
| `get(key, /)` | `cls[key]` (by name) | `cls[key]` (by name) |
| `from_value(value, /)` | `cls(value)` | `cls(value)` (rejects `bool`) |
| `contains(key, /)` | `key in cls.__members__` (by name) | `key in cls.__members__` (by name) |
| `resolve(item, /)` | Accepts member, name, or value; raises `ValueError` | Accepts member, `int` value (excluding `bool`), or `str` name; raises `ValueError` |
| `try_resolve(item, /)` | Returns `Self \| None` | Returns `Self \| None` |
| `can_resolve(item, /)` | Returns `bool` | Returns `bool` (returns `False` for `bool` inputs) |

### Behavior & notes

- `values(unique=True)` deduplicates in declaration order via `dict.fromkeys(...)`.
- **`contains(key)` checks member names, not values.** Use `can_resolve(item)` to test either name or value.
- `BaseIntEnum.resolve`, `can_resolve`, and `from_value` explicitly reject `bool` values (`True`/`False` do not match `1`/`0`).

---

## Sorting (`models/_sort.py`)

Source: [`src/pyqi/models/_sort.py`](../src/pyqi/models/_sort.py).
Import: `from pyqi import SortOrder, SortOptions, SortOptionsDict`.

```python
class SortOrder(BaseStrEnum):
    ASCENDING = "ascending"    # auto()
    DESCENDING = "descending"  # auto()

class SortOptionsDict(TypedDict):
    on: str
    by: str
    order: Any  # K bound to int | str | StrEnum | IntEnum | SortOrder

@dataclass
class SortOptions(Serial[SortOptionsDict], Generic[K]):
    on: str
    by: str
    order: K

    @classmethod
    def from_dict(cls, data: SortOptionsDict | dict[str, Any]) -> Self: ...
    def to_dict(self) -> SortOptionsDict | dict[str, Any]: ...
```

- `from_dict` requires `'on'`, `'by'`, and `'order'` (propagating `KeyError`/`ValueError`, wrapping other errors in `RuntimeError`). It stores `data['order']` verbatim without coercing to `SortOrder`.

---

## Update Manifest (`models/_update.py`)

Source: [`src/pyqi/models/_update.py`](../src/pyqi/models/_update.py).
Import: `from pyqi import UpdateManifest, UpdateManifestDict`.

```python
class UpdateManifestDict(TypedDict):
    success: bool
    started_at: str
    completed_at: str
    ref_date_used: str
    updated: Any
    message: NotRequired[str | None]
    error: NotRequired[str | None]

@dataclass
class UpdateManifest(Json.Serial[UpdateManifestDict], Generic[T]):
    success: bool
    started_at: datetime
    completed_at: datetime
    ref_date_used: date
    updated: T
    message: str | None = None
    error: str | None = None

    @classmethod
    def from_dict(cls, data: UpdateManifestDict | dict[str, Any]) -> Self: ...
```

- `from_dict` parses `started_at` and `completed_at` with `dt.Datetime.parse(...)` and `ref_date_used` with `dt.Date.parse(...)` (returning a `dt.date`). Defaults `updated` to `{}` if omitted.

---

## CSV & Spreadsheet Metadata (`models/_csv.py`, `models/_spreadsheet.py`)

Sources: [`src/pyqi/models/_csv.py`](../src/pyqi/models/_csv.py), [`src/pyqi/models/_spreadsheet.py`](../src/pyqi/models/_spreadsheet.py).
Import: `from pyqi import Csv, Delimiter, get_header_length, SpreadsheetMeta, SpreadsheetFileExt`.

```python
class Delimiter(BaseStrEnum):
    TAB = "\t"
    NEW_LINE = "\n"
    COMMA = ","
    PIPE = "|"
    SEMICOLON = ";"
    COLON = ":"

def get_header_length(
    path: str | Path,
    /,
    encoding: str = "utf-8",
    delimiter: str | Delimiter | None = None,
) -> int: ...
```

- `get_header_length` parses the first record via `csv.reader` (handling quoted delimiters properly; falls back to `str.split` for multi-character delimiters) and returns `0` for empty files.
- When `delimiter is None`, defaults to `","` for `.csv` files and `"\t"` otherwise.

```python
@dataclass(frozen=True)
class SpreadsheetMeta:
    is_excel: bool
    separator: str | None = None
    encoding: str | None = None

class SpreadsheetFileExt(MetaEnum):
    XLSX = (".xlsx", SpreadsheetMeta(is_excel=True))
    XLS  = (".xls",  SpreadsheetMeta(is_excel=True))
    XLSB = (".xlsb", SpreadsheetMeta(is_excel=True))
    XLSM = (".xlsm", SpreadsheetMeta(is_excel=True))
    CSV  = (".csv",  SpreadsheetMeta(is_excel=False, separator=","))
    TSV  = (".tsv",  SpreadsheetMeta(is_excel=False, separator="\t"))

    @property
    def separator(self) -> str: ...     # raises ValueError for Excel members
    @property
    def is_excel(self) -> bool: ...
    @classmethod
    @cache
    def excel_extensions(cls) -> list[str]: ...  # [".xlsx", ".xls", ".xlsb", ".xlsm"]
```


---

## Filter Specifications (`models/_filter/`)

Sources:
- [`src/pyqi/models/_filter/operator.py`](../src/pyqi/models/_filter/operator.py)
- [`src/pyqi/models/_filter/_filter.py`](../src/pyqi/models/_filter/_filter.py)
- [`src/pyqi/models/_filter/group.py`](../src/pyqi/models/_filter/group.py)

Import: `from pyqi import NumberOperator, Operator, Filter, FilterDict, is_filter_dict, LogicalOperator, FilterGroup, FilterGroupDict`.
Submodule-only: `from pyqi.models._filter.group import is_filter_group_dict`.

### Operators

`NumberOperator(BaseStrEnum)`:
`IS_EQUAL_TO`, `IS_NOT_EQUAL_TO`, `IS_GREATER_THAN_OR_EQUAL_TO`, `IS_GREATER_THAN`, `IS_LESS_THAN_OR_EQUAL_TO`, `IS_LESS_THAN`.

`Operator(BaseStrEnum)`:
All 6 `NumberOperator` values plus `CONTAINS`, `DOES_NOT_CONTAIN`, `STARTS_WITH`, `ENDS_WITH`, `IS_NULL`, `IS_NOT_NULL`, `IS_BETWEEN`, `IS_IN`, `IS_NOT_IN` (each member's value equals its name).

`LogicalOperator(BaseStrEnum)`: `AND = "AND"`, `OR = "OR"`.

### `Filter` & `FilterGroup`

```python
class FilterDict(TypedDict):
    field: str
    operator: str
    value: Any
    negate: NotRequired[bool]

def is_filter_dict(value: Any, /) -> TypeGuard[FilterDict]: ...

@dataclass
class Filter(Json.Serial[FilterDict]):
    field: str
    operator: Operator
    value: Any
    negate: bool

    def __init__(
        self,
        field: str,
        operator: str | Operator,
        value: Any = None,
        negate: bool = False,
    ) -> None: ...

    @classmethod
    def from_dict(cls, data: FilterDict | dict[str, Any], /) -> Self: ...
    def to_dict(self) -> FilterDict | dict[str, Any]: ...
```

```python
class FilterGroupDict(TypedDict):
    operator: str
    filters: list[FilterDict | FilterGroupDict]

def is_filter_group_dict(value: Any, /) -> TypeGuard[FilterGroupDict]: ...

@dataclass
class FilterGroup(Json.Serial[FilterGroupDict]):
    operator: LogicalOperator = LogicalOperator.AND
    filters: list[Filter | FilterGroup] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: FilterGroupDict | dict[str, Any], /) -> Self: ...
    def to_dict(self) -> FilterGroupDict | dict[str, Any]: ...
    def valid_filter_items(
        self, valid_fields: set[str], /, _raise_on_empty: bool = True
    ) -> list[Filter | FilterGroup]: ...
    @staticmethod
    def get_valid_filter_items(
        items: list[Filter | FilterGroup],
        valid_fields: set[str],
        /,
        _raise_on_empty: bool = True,
    ) -> list[Filter | FilterGroup]: ...
    def with_filters(
        self,
        filters: list[Filter | FilterGroup],
        /,
        operator: LogicalOperator | None = None,
    ) -> FilterGroup: ...
```

### Behavior & notes

- `Filter.__init__` resolves `operator` via `Operator.resolve(operator)` (raises `ValueError` if unknown). `Filter.from_dict` requires `'field'`, `'operator'`, `'value'` and wraps errors in `RuntimeError`.
- `FilterGroup.from_dict` defaults `'operator'` to `'AND'` and `'filters'` to `[]`; wraps errors in `RuntimeError`.
- `is_filter_group_dict` validates nested `FilterGroupDict`s recursively, so `FilterGroup.from_dict` supports arbitrary nesting depth.
- `get_valid_filter_items` prunes nested groups that have no remaining valid fields (passing `_raise_on_empty=False` during recursion) and raises `ValueError` only at the top level when `_raise_on_empty=True` and zero valid items remain.

```python
from pyqi import Filter, FilterGroup, LogicalOperator, Operator

group = FilterGroup.from_dict({
    "operator": "AND",
    "filters": [
        {"field": "status", "operator": "IS_EQUAL_TO", "value": "OPEN"},
        {"field": "amount", "operator": "IS_GREATER_THAN", "value": 100},
    ],
})
kept = group.valid_filter_items({"status", "amount"})
```
