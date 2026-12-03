# Collections, Strings & Functions (`pyqi.Array`, `pyqi.String`, `pyqi.Function`)

Canonical internal modules: `pyqi._array`, `pyqi._string`, `pyqi._function`.
Top-level aliases: `pyqi.Array`, `pyqi.String`, `pyqi.Function`, plus
`pyqi.MutReducer` (direct re-export of `pyqi._array._reduce.MutReducer`).

```python
from pyqi import Array, String, Function, MutReducer
```

---

## Array Utilities (`pyqi._array` / `pyqi.Array`)

Sources:
- [`src/pyqi/_array/__init__.py`](../src/pyqi/_array/__init__.py)
- [`src/pyqi/_array/functions.py`](../src/pyqi/_array/functions.py)
- [`src/pyqi/_array/_filter.py`](../src/pyqi/_array/_filter.py)
- [`src/pyqi/_array/_find.py`](../src/pyqi/_array/_find.py)
- [`src/pyqi/_array/_flat.py`](../src/pyqi/_array/_flat.py)
- [`src/pyqi/_array/_reduce.py`](../src/pyqi/_array/_reduce.py)
- [`src/pyqi/_array/matrix.py`](../src/pyqi/_array/matrix.py) (accessible as `Array.matrix`)

### Core functions (`functions.py`, `_filter.py`, `_find.py`, `_flat.py`)

| Function | Signature | Behavior & Caveats |
| --- | --- | --- |
| `Array.map` | `(arr: Iterable[T], fn: Callable[[T], U], /) -> list[U]` | Eager list comprehension `[fn(x) for x in arr]`. |
| `Array.forEach` | `(arr: Iterable[T], fn: Callable[[T], U], /) -> None` | Calls `fn(x)` for side effects on each element. |
| `Array.partition` | `(arr: Iterable[T], batch_size: int, /) -> list[tuple[T, ...]]` | Splits into fixed-size tuples (last may be shorter). Validates `batch_size` via `require.positive_integer` (`ValueError` if `<= 0` or non-int). |
| `Array.every` | `(arr: Iterable[T], fn: Callable[[T], bool] = bool, /) -> bool` |  short-circuits if encounter element in arr where fn(element) is False |
| `Array.some` | `(arr: Iterable[T], fn: Callable[[T], bool] = bool, /) -> bool` |  short-circuits if encounter element in arr where fn(element) is True. |
| `Array.isArray` | `(arr: Any) -> TypeGuard[list[Any] \| tuple[Any, ...]]` | `isinstance(arr, (list, tuple))`. |
| `Array.isNonAtomicSequence` | `(arr: Any) -> TypeGuard[Sequence[Any]]` | `isinstance(arr, Sequence) and not is_atomic(arr)` (excludes `str`, `bytes`, `bytearray`). |
| `Array.filter` | `(arr: Iterable[T], fn: Callable[[T], Any] \| None, /) -> list[Any]` | When `fn is None`, filters out only `None` (unlike Python's `filter(None, ...)` which drops all falsy values). |
| `Array.filter_map` | `(arr: Iterable[T], fn: Callable[[T], U \| None], /) -> list[U]` | Applies `fn` and keeps non-`None` results. |
| `Array.find` | `(arr: Iterable[T], fn: Callable[[T], bool], /, *, unique: bool = False, strict: bool = False) -> T \| None` | Returns first match or `None`. Short-circuits on the 1st match when `unique=False`, and on the 2nd match when `unique=True`. Raises `ValueError` if `strict=True` and 0 matches, or if `unique=True` and >1 matches. |
| `Array.can_flatten` | `(value: object, /) -> bool` | `isinstance(value, Iterable) and not is_atomic(value) and not isinstance(value, Mapping)`. |
| `Array.flat1` | `(arr: Iterable[Iterable[T]], /) -> list[T]` | Fast C-level `list(itertools.chain.from_iterable(arr))` for already-nested non-atomic iterables. **Note:** does not guard elements, so passing a 1D iterable of `str`/`bytes`/`dict` iterates them directly; use `Array.flat` for mixed or potentially atomic/mapping items. |
| `Array.flat` | `(arr: Iterable[Any], /, depth: int = 1) -> list[Any]` | Flattens nested non-atomic, non-`Mapping` iterables up to `depth` levels (`depth <= 0` returns `list(arr)`). Preserves `str`, `bytes`, `bytearray`, and `dict`/`Mapping` items intact. |
| `Array.flatten_all` | `(arr: Iterable[Any], /) -> list[Any]` | Recursively flattens all nested non-atomic, non-`Mapping` iterables. |

### Reduction (`_reduce.py`)

```python
Array.reduce(arr: Iterable[T], fn: Callable[..., Any], acc=_MISSING, /, start_offset: int = 0) -> Any
Array.reduce_mut(arr: Iterable[T], fn: Callable[[U, T, int], None] | Callable[[U, T], None], acc: U, /, start_offset: int = 0) -> U

Array.dict_reducer(fn: Callable[[T], tuple[K, V]], /) -> Callable[[dict[K, V], T, int], dict[K, V]]
Array.list_reducer(fn: Callable[[T], U], /) -> Callable[[list[U], T, int], list[U]]
Array.set_reducer(fn: Callable[[T], U], /) -> Callable[[set[U], T, int], set[U]]

class MutReducer:  # also pyqi.MutReducer / Array.MutReducer
    @staticmethod
    def dict(fn: Callable[[T], tuple[K, V]], /) -> Callable[[dict[K, V], T, int], dict[K, V]]: ...
    @staticmethod
    def list(fn: Callable[[T], U], /) -> Callable[[list[U], T, int], list[U]]: ...
    @staticmethod
    def set(fn: Callable[[T], U], /) -> Callable[[set[U], T, int], set[U]]: ...
```

- Both `reduce` and `reduce_mut` inspect `fn` via `inspect.signature(fn)` to support either `(acc, curr)` or `(acc, curr, index)` reducers (raising `TypeError` if neither binds; C builtins without inspectable signatures may fail `inspect.signature`).
- Omitting `acc` in `reduce` seeds `acc` with the first item (starting `index` at `1 + start_offset`) and raises `ValueError` on an empty iterable.
- `reduce_mut` ignores `fn`'s return value and returns the mutated `acc`.

### Matrix helper (`_array/matrix.py`)

```python
Array.matrix.standardize_row_length(
    rows: Sequence[Sequence[Any]],
    /,
    num_cols: int | None = None,
    fill_value: Any | None = None,
) -> list[list[Any]]
```

Returns `[]` for empty `rows`; otherwise pads rows shorter than `num_cols` (default: `max(len(r) for r in rows)`) with `fill_value` and truncates rows longer than `num_cols`.

```python
from pyqi import Array, MutReducer

by_len = Array.reduce(["a", "bb", "ccc"], MutReducer.dict(lambda s: (s, len(s))), {})
# {"a": 1, "bb": 2, "ccc": 3}
```

---

## String Utilities (`pyqi._string` / `pyqi.String`)

Sources:
- [`src/pyqi/_string/__init__.py`](../src/pyqi/_string/__init__.py)
- [`src/pyqi/_string/_input.py`](../src/pyqi/_string/_input.py)
- [`src/pyqi/_string/_enum.py`](../src/pyqi/_string/_enum.py)
- [`src/pyqi/_string/_condition.py`](../src/pyqi/_string/_condition.py)

### Input normalization & enum (`_input.py`, `_enum.py`)

```python
String.StrInput = str | Sequence[str]
String.ResolvedStrInput = tuple[str, ...]
String.resolve_str_input(s: StrInput, /, require_non_empty: bool = True) -> tuple[str, ...]
String.BaseEnum  # empty subclass of pyqi.models._enum.BaseStrEnum
```

- **Caveats in `resolve_str_input`:**
  - Checks `require_non_empty` via `all(result)` — an empty string `""` or `[""]` or empty list `[]` or empty tuple `()` raises `ValueError`


### String Conditions (`_condition.py`)

Exports on `pyqi.String`:
- `StringCondition` (also aliased `String.Condition`)
- `StringConditionOptions` (also aliased `String.ConditionOptions`)
- `StringConditionOptionsDict` (also aliased `String.ConditionOptionsDict`)
- `STRING_CONDITION_REGISTRY: CallableRegistry[StringCondition, StringPredicate]`
- `compile_condition_options(o: StringConditionOptions | StringConditionOptionsDict, /) -> Partial`
- Predicate functions:
  - `contains(s: str, /, target: StrInput, ignore_case: bool = True, require_all: bool = False) -> bool`
  - `not_contains(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `equals(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `not_equals(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `endswith(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `not_endswith(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `startswith(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `not_startswith(s: str, /, target: StrInput, ignore_case: bool = True) -> bool`
  - `matches(s: str, /, target: Arbitrary[str | re.Pattern[str]], ignore_case: bool = True, require_all: bool = False) -> bool`
  - `not_matches(s: str, /, target: Arbitrary[str | re.Pattern[str]], ignore_case: bool = True) -> bool`

`StringCondition(BaseStrEnum)` members:
`CONTAINS`, `IS_EQUAL_TO`, `EQUALS` (alias for `IS_EQUAL_TO`), `ENDS_WITH`,
`STARTS_WITH`, `MATCHES`, `DOES_NOT_CONTAIN`, `IS_NOT_EQUAL_TO`,
`NOT_EQUALS` (alias for `IS_NOT_EQUAL_TO`), `DOES_NOT_END_WITH`,
`DOES_NOT_START_WITH`, `DOES_NOT_MATCH`.

```python
class StringConditionOptionsDict(TypedDict, total=False):
    condition: Required[str | StringCondition]
    target: Required[StrInput]
    ignore_case: bool
    require_all: bool

@dataclass
class StringConditionOptions(Serial[StringConditionOptionsDict]):
    condition: StringCondition
    ignore_case: bool = True
    require_all: bool = False
    # __init__(self, condition: StringCondition, target: StrInput, ignore_case: bool = True, require_all: bool = False)
    # @property target -> tuple[str, ...] (setter accepts StrInput)
    # @property case_sensitive -> bool  (not self.ignore_case)
    # @classmethod from_dict(cls, data) -> Self
```

### Behavior & caveats

- `ignore_case` defaults to `True` on every predicate and on `StringConditionOptions`.
- `require_all` only affects `CONTAINS` and `MATCHES`; on all other registered conditions it is ignored (`require_all=False` semantics: match any / match none).
- `matches` uses `re.search`
  -  Pre-compiled `re.Pattern` targets ignore the `ignore_case` flag (their own compiled flags apply).

```python
from pyqi import String

pred = String.compile_condition_options({
    "condition": "ENDS_WITH",
    "target": [".csv", ".tsv"],
})
assert pred("Report.CSV") is True
```

---

## Function Wrappers (`pyqi._function` / `pyqi.Function`)

Sources:
- [`src/pyqi/_function/__init__.py`](../src/pyqi/_function/__init__.py)
- [`src/pyqi/_function/_deferred.py`](../src/pyqi/_function/_deferred.py)
- [`src/pyqi/_function/_partial.py`](../src/pyqi/_function/_partial.py)

```python
class Deferred(Generic[P, R]):
    fn: Callable[P, R]
    def __init__(self, fn: Callable[P, R], /, *args: P.args, **kwargs: P.kwargs) -> None: ...
    def __call__(self) -> R: ...
    def invoke(self) -> R: ...
    @property
    def args(self) -> tuple[Any, ...]: ...
    @property
    def kwargs(self) -> dict[str, Any]: ...

class Partial(Generic[A, P, R]):
    fn: Callable[Concatenate[A, P], R]
    def __init__(self, fn: Callable[Concatenate[A, P], R], /, *args: P.args, **kwargs: P.kwargs) -> None: ...
    def __call__(self, arg: A, /) -> R: ...
    def invoke(self, arg: A, /) -> R: ...  # calls self.fn(arg, *self._args, **self._kwargs)
    @property
    def args(self) -> tuple[Any, ...]: ...
    @property
    def kwargs(self) -> dict[str, Any]: ...

class PartialSecond(Generic[A, B, P, R]):
    fn: Callable[Concatenate[A, B, P], R]
    def __init__(self, fn: Callable[Concatenate[A, B, P], R], first: A, /, *args: P.args, **kwargs: P.kwargs) -> None: ...
    def __call__(self, arg: B, /) -> R: ...
    def invoke(self, arg: B, /) -> R: ...  # calls self.fn(self._first, arg, *self._args, **self._kwargs)
    @property
    def first(self) -> A: ...
    @property
    def args(self) -> tuple[Any, ...]: ...
    @property
    def kwargs(self) -> Mapping[str, Any]: ...  # returns a shallow copy
```

### Behavior & caveats

- **`Partial` binds trailing arguments (opposite of `functools.partial`):**  The single runtime argument `arg` is passed as the **first** positional argument (`fn(arg, *bound_args, **bound_kwargs)`). Designed for predicates/callbacks like `Function.Partial(String.contains, "foo", ignore_case=True)`.
  - (I should probably rename it but am electing to avoid downstream bugs for now).
- `PartialSecond` binds argument 1 (`first`) and arguments 3+, supplying argument 2 at call time (`fn(first, arg, *bound_args, **bound_kwargs)`).
- `Partial.kwargs` and `Deferred.kwargs` return the live internal dict; `PartialSecond.kwargs` returns a shallow copy.

```python
from pyqi import Function, String

is_onedrive = Function.Partial(String.contains, "onedrive - ", ignore_case=True)
assert is_onedrive("C:\\Users\\me\\OneDrive - Acme\\report.xlsx") is True

deferred = Function.Deferred(pow, 2, 10)
assert deferred() == 1024
```
