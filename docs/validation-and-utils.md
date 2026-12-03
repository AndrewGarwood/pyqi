# Validation, Utilities & Core Types (`pyqi.validation`, `pyqi.utils`, `pyqi.types`)

This guide covers runtime type guards and precondition validators
(`pyqi.validation`), module-export and safe-reflection helpers (`pyqi.utils`),
and core type aliases/descriptors/protocols (`pyqi.types`).

## Import surface

```python
from pyqi import (
    # Validation namespaces:
    validate,   # pyqi.validation (star-imports guard + require)
    guard,      # pyqi.validation.guard
    require,    # pyqi.validation.require
    # Utils:
    safe,       # pyqi.utils.safe
    export, export_symbols, HasDunderName,
    # Core types:
    Primitive, Atomic, is_primitive, is_atomic,
    Arbitrary, Resolved, resolve_arbitrary,
    FlexStr, FlexInt,
    cached_classproperty,
    SupportsComparison,
)

```

---

## Validation: Guards (`pyqi.validation.guard` / `pyqi.guard`)

Sources:
- [`src/pyqi/validation/guard/__init__.py`](../src/pyqi/validation/guard/__init__.py)
- [`src/pyqi/validation/guard/_string.py`](../src/pyqi/validation/guard/_string.py)
- [`src/pyqi/validation/guard/number.py`](../src/pyqi/validation/guard/number.py)

All guard functions are `TypeGuard` predicates returning `bool`. Numeric guards
explicitly exclude `bool` (`not isinstance(value, bool)`).

| Function | Signature | Condition | Exported on `pyqi.guard` / `pyqi.validate`? |
| --- | --- | --- | --- |
| `is_non_empty_string` | `(value: StringT \| Any, /) -> TypeGuard[StringT]` | `isinstance(value, str) and bool(value.strip())` | Yes |
| `is_integer` | `(value: Any, /) -> TypeGuard[int]` | `isinstance(value, int)` and not `bool` | Yes |
| `is_float` | `(value: Any, /) -> TypeGuard[float]` | `isinstance(value, float)` | Yes |
| `is_number` | `(value: Any, /) -> TypeGuard[int \| float]` | `isinstance(value, (int, float))` and not `bool` | Yes |
| `is_positive_integer` | `(value: Any, /) -> TypeGuard[int]` | `is_integer(value) and value > 0` | Yes |
| `is_positive_number` | `(value: Any, /) -> TypeGuard[int \| float]` | `is_number(value) and value > 0` | Yes |
| `is_non_negative_integer` | `(value: Any, /) -> TypeGuard[int]` | `is_integer(value) and value >= 0` | Yes |
| `is_non_negative_number` | `(value: Any, /) -> TypeGuard[int \| float]` | `is_number(value) and value >= 0` | Yes |

Type aliases in `guard.number`: `Integer = int`, `Float = float`.

---

## Validation: Preconditions (`pyqi.validation.require` / `pyqi.require`)

Sources:
- [`src/pyqi/validation/require/__init__.py`](../src/pyqi/validation/require/__init__.py)
- [`src/pyqi/validation/require/_string.py`](../src/pyqi/validation/require/_string.py)
- [`src/pyqi/validation/require/number.py`](../src/pyqi/validation/require/number.py)

Every `require.*` function validates `value` (positional-only), raises with a
formatted `lute.LogMsg.bad_arg(...)` message naming `name` (default `'arg'`),
and returns `value` unchanged on success.

| Function | Signature | Exception on failure |
| --- | --- | --- |
| `require.non_empty_string` | `(value: StringT, /, name: str = 'arg') -> StringT` | `ValueError` |
| `require.integer` | `(value: Any, /, name: str = 'arg') -> int` | `TypeError` |
| `require.float` | `(value: Any, /, name: str = 'arg') -> float` | `TypeError` |
| `require.number` | `(value: Any, /, name: str = 'arg') -> int \| float` | `TypeError` |
| `require.positive_integer` | `(value: Any, /, name: str = 'arg') -> int` | `ValueError` |
| `require.positive_number` | `(value: Any, /, name: str = 'arg') -> int \| float` | `ValueError` |
| `require.non_negative_integer` | `(value: Any, /, name: str = 'arg') -> int` | `ValueError` |
| `require.non_negative_number` | `(value: Any, /, name: str = 'arg') -> int \| float` | `ValueError` |

### Caveats

- Type-only checks (`integer`, `float`, `number`) raise `TypeError`, while range checks (`positive_*`, `non_negative_*`, `non_empty_string`) raise `ValueError` even when given a wrong type (e.g., `str` or `bool`).
- None of the `require.number` functions carry explicit return-type annotations in source (static type checkers infer `Any`).

```python
from pyqi import guard, require

def set_retries(count: int, label: str) -> tuple[int, str]:
    count = require.positive_integer(count, name="count")
    label = require.non_empty_string(label, name="label")
    return count, label
```

---

## Utilities (`pyqi.utils`)

Sources:
- [`src/pyqi/utils/__init__.py`](../src/pyqi/utils/__init__.py)
- [`src/pyqi/utils/module.py`](../src/pyqi/utils/module.py)
- [`src/pyqi/utils/safe.py`](../src/pyqi/utils/safe.py)

### Module export helpers (`utils/module.py`)

Re-exported at top-level `pyqi`:

```python
class HasDunderName(Protocol):
    @property
    def __name__(self) -> str: ...

def export_symbols(*items: HasDunderName) -> tuple[str, ...]: ...  # tuple(x.__name__ for x in items)
def export(*items: HasDunderName | str) -> list[str]: ...          # [x if isinstance(x, str) else x.__name__ ...]
```

Used across `pyqi` modules to build `__all__` without duplicating symbol names as strings.

### Safe reflection & diagnostics (`utils/safe.py`)

Accessible as `pyqi.safe` or `pyqi.utils.safe`. Intended for non-throwing
diagnostic/logging inspection (e.g., COM objects, arbitrary user values).

```python
safe.readattr(
    obj: Any,
    attr: str,
    /,
    use_repr: bool = False,
    *,
    missing_val: Any = "<unavailable>",
) -> Any

safe.invoke_method(obj: Any, method: str, *args, **kwargs) -> Any
safe.execute_deferred(fn: Callable[[], Any], /) -> Any
safe.to_str(value: Any, /, use_repr: bool = False) -> str | Literal["<unprintable>"]
safe.attr_label(value: Any, attr: str, /) -> str
```

#### Behavior & caveats

- `readattr`: returns `missing_val` if attribute is absent, `value` (or `repr(value)` if `use_repr=True`) if present, or `f"<unavailable> ({type(e).__name__}) {e}"` if `getattr` or `repr` raises.
- `invoke_method`: looks up `method` via `readattr`, returns `"<unavailable>"` if missing, `"<not_callable>"` if not callable, or calls `method(*args, **kwargs)` returning `f"<method_failed> method={getfullargspec(...)} ({type(e).__name__}) {e}"` on failure.
  - **Caveat 1:** If `readattr` failed with an exception, it returns `"<unavailable> (Exc) ..."`, which does not equal `"<unavailable>"` — `invoke_method` therefore returns `"<not_callable>"` instead of `"<unavailable>"`.
  - **Caveat 2:** Both `invoke_method` and `execute_deferred` call `inspect.getfullargspec(...)` inside their `except` handlers; if the failing callable is a C builtin/object without an inspectable signature, `getfullargspec` itself can raise `TypeError`.
- `execute_deferred`: invokes `fn()` and catches exceptions into `"<execution_failed> function=... (Exc) ..."`.
- `to_str`: returns `str(value)` or `repr(value)`, falling back to `"<unprintable>"`.
- `attr_label`: returns `f"{value.__name__}.{attr}"` if `isinstance(value, type)` else `f"{type(value).__name__}.{attr}"` (fallback `f"<unknown>.{attr}"`).

---

## Core Types (`pyqi.types`)

Source: [`src/pyqi/types.py`](../src/pyqi/types.py). All symbols below are re-exported at top-level `pyqi`.

| Symbol | Definition / Signature | Behavior & Notes |
| --- | --- | --- |
| `Primitive` | `str \| int \| float \| bool \| None` | Type alias. |
| `is_primitive` | `(value: Any, /) -> TypeGuard[Primitive]` | `value is None or isinstance(value, (str, int, float, bool))`. |
| `Atomic` | `str \| bytes \| bytearray` | Iterables treated as scalar values rather than collections. |
| `is_atomic` | `(value: Any, /) -> TypeGuard[Atomic]` | `isinstance(value, (str, bytes, bytearray))`. |
| `Arbitrary[T]` | `T \| Iterable[T]` | Generic type alias for scalar-or-iterable inputs. |
| `Resolved[T]` | `tuple[T, ...]` | Generic type alias for normalized `Arbitrary[T]`. |
| `resolve_arbitrary` | `(value: Arbitrary[T], /, atomic_to_singleton: bool = True, none_to_empty: bool = True) -> tuple[T, ...]` | Normalizes scalar or 1D iterable to `tuple`. If `none_to_empty` and `value is None` -> `()`. If `atomic_to_singleton` and `is_atomic(value)` -> `(value,)`. Else `tuple(value)` if `Iterable`, else `(value,)`. **Caveat:** `dict` is an `Iterable`, so `resolve_arbitrary({"a": 1})` returns `("a",)`. |
| `cached_classproperty` | Descriptor class | Computes `func(owner)` on first class/instance access and overwrites the descriptor on `owner` with the cached value (`setattr(owner, func.__name__, value)`). |
| `SupportsComparison[T_CNTRV]` | `@runtime_checkable Protocol` | Requires `__lt__` and `__gt__`. At runtime `isinstance(x, SupportsComparison)` checks attribute presence only, not comparability with a specific target type. |

```python
from pyqi import resolve_arbitrary, cached_classproperty

assert resolve_arbitrary("abc") == ("abc",)
assert resolve_arbitrary(["a", "b"]) == ("a", "b")
assert resolve_arbitrary(None) == ()

class Config:
    @cached_classproperty
    def version(cls) -> str:
        return "1.0"
```
