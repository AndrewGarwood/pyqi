# JSON & Serializable Models (`pyqi._json` / `pyqi.Json`)

`pyqi.Json` (canonical module `pyqi._json`) provides typed JSON readers,
in-memory string/bytes loaders, writers, JSON type guards, and the `Serial[T]`
abstract base class used by serializable models across `pyqi`.

## Import surface

```python
from pyqi import Json

# Submodules on `pyqi.Json`:
#   Json.read   -> pyqi._json.read
#   Json.load   -> pyqi._json.load
#   Json.write  -> pyqi._json.write
#
# Direct exports on `pyqi.Json`:
#   Types:       SupportsToDict, JsonRawSequence, JsonScalar, JsonValue,
#                JsonObject, JsonArray, JsonDict, is_json_value, is_json_object
#   Serial:      Serial, serialize, is_serializeable, DataModelError, ObjectSource
#   Read aliases:  read_file, read_object, read_array, read_scalar
#   Load aliases:  load_sequence, load_object, load_array, load_scalar
#   Write aliases: write_file, to_str, stringify (both alias write.dumpstr)
```

---

## Types & Guards (`_json/types.py`)

Source: [`src/pyqi/_json/types.py`](../src/pyqi/_json/types.py). Exported on `pyqi.Json`.

```python
@runtime_checkable
class SupportsToDict(Protocol[T_co]):  # T_co bound to Mapping
    def to_dict(self) -> T_co: ...

JsonRawSequence = str | bytes | bytearray
JsonScalar = Primitive                 # str | int | float | bool | None
JsonValue = JsonScalar | list["JsonValue"] | dict[str, "JsonValue"]
JsonObject = dict[str, JsonValue]
JsonArray = list[JsonValue]
JsonDict = T | dict[str, Any]          # T bound to Mapping (e.g., TypedDict)

def is_json_value(value: Any, /) -> TypeGuard[JsonValue]: ...
def is_json_object(value: Any, /) -> TypeGuard[JsonObject]: ...
```

- `is_json_value` recursively accepts primitives, `list`/`tuple` (via `Array.isArray`) of JSON values, and `dict` with `str` keys and JSON values. (Note: `tuple` returns `True`.)
- `is_json_object` checks `isinstance(value, dict) and is_json_value(value)`.

---

## Reading, Loading & Writing (`_json/read.py`, `_json/load.py`, `_json/write.py`)

Sources:
- [`src/pyqi/_json/read.py`](../src/pyqi/_json/read.py)
- [`src/pyqi/_json/load.py`](../src/pyqi/_json/load.py)
- [`src/pyqi/_json/write.py`](../src/pyqi/_json/write.py)

### From files (`Json.read.*`)

| `Json` alias | Signature | Validation |
| --- | --- | --- |
| `read_file` | `read.file(path: str \| Path, /, **kwargs) -> JsonValue` | Any JSON value |
| `read_object` | `read.object(path: str \| Path, /, **kwargs) -> dict[str, Any]` | Requires `dict` |
| `read_array` | `read.array(path: str \| Path, /, **kwargs) -> list[Any]` | Requires `list` |
| `read_scalar` | `read.scalar(path: str \| Path, expected_type: type[T], /, **kwargs) -> T` | Requires `isinstance(value, expected_type)`; rejects `bool` when `expected_type is int` |

### From strings / bytes (`Json.load.*`)

| `Json` alias | Signature | Validation |
| --- | --- | --- |
| `load_sequence` | `load.sequence(src: JsonRawSequence, /, **kwargs) -> JsonValue` | Any JSON value |
| `load_object` | `load.object(src: JsonRawSequence, /, **kwargs) -> dict[str, Any]` | Requires `dict` |
| `load_array` | `load.array(src: JsonRawSequence, /, **kwargs) -> list[Any]` | Requires `list` |
| `load_scalar` | `load.scalar(src: JsonRawSequence, expected_type: type[T], /, **kwargs) -> T` | Same as `read.scalar` |

### Writing (`Json.write.*`)

| `Json` alias | Signature | Behavior |
| --- | --- | --- |
| `write_file` | `write.file(data: Any, path: str \| Path, /, indent: int = 4, **kwargs) -> Path` | Creates missing parent dirs (`parents=True, exist_ok=True`), writes UTF-8 JSON, returns `Path(path)`. |
| `to_str` / `stringify` | `write.dumpstr(data: Any, /, indent: int = 4, **kwargs) -> str` | `json.dumps(data, indent=indent, **kwargs)`. |

### Error behavior

All `read.*`, `load.*`, and `write.*` functions preserve and re-raise the
underlying exception type (`FileNotFoundError` / `OSError`, `UnicodeError`,
`json.JSONDecodeError`, `TypeError`, `ValueError`) after attaching a structured
`lute.LogMsg` context note via `e.add_note(...)`. Files are opened UTF-8.

```python
from pyqi import Json

payload = Json.load_object('{"env": "prod", "retries": 3}')
Json.write_file(payload, "out/config.json", indent=2)
loaded = Json.read_object("out/config.json")
```

---

## Serializable Base Class & Helpers (`_json/_serial.py`)

Source: [`src/pyqi/_json/_serial.py`](../src/pyqi/_json/_serial.py). Exported on `pyqi.Json`.

```python
class DataModelError(ValueError): ...

ObjectSource = SupportsToDict[T] | JsonDict[T] | str | Path | bytes

def is_serializeable(value: Any, /) -> TypeGuard[JsonValue | Serial]: ...  # note spelling: `serializeable`
def serialize(value: Any, /) -> JsonValue: ...
```

`serialize(value)` converts:
1. `Serial` -> `value.to_dict()`
2. `SupportsToDict` -> `serialize(value.to_dict())`
3. `Primitive` (`str | int | float | bool | None`) -> unchanged
4. `os.PathLike` (`Path`, etc.) -> `os.fspath(value)` (`str`)
5. `date | datetime | time` -> `value.isoformat()`
6. `Enum` -> `serialize(value.value)`
7. `list | tuple` (`Array.isArray`) -> `list` of recursively serialized elements
8. `Mapping` -> `{str(k): serialize(v) for k, v in value.items()}`
9. Anything else -> raises `DataModelError` (subclass of `ValueError`).

### `Serial[T]` (`ABC, Generic[T]`, `T` bound to `Mapping`)

Subclasses **must** implement `@classmethod def from_dict(cls, data: JsonDict[T], /) -> Self`.

```python
class Serial(ABC, Generic[T]):
    @classmethod
    def keys(cls) -> tuple[str, ...]: ...
    @property
    def cached_keys(self) -> tuple[str, ...]: ...
    def reload_cached_keys(self) -> None: ...
    def items(self) -> tuple[tuple[str, Any | None], ...]: ...

    @classmethod
    @abstractmethod
    def from_dict(cls, data: JsonDict[T], /) -> Self: ...
    def to_dict(self) -> JsonDict[T]: ...
    def to_strict_dict(self) -> JsonDict[T]: ...

    @classmethod
    def from_json(cls, src: str | bytes | Path | os.PathLike[str], /) -> Self: ...
    @classmethod
    def from_json_file(cls, path: str | Path, /) -> Self: ...
    @classmethod
    def from_object_source(cls, src: Self | ObjectSource[T], /) -> Self: ...

    def to_json_string(self, *, indent: int | None = 4, sort_keys: bool = False) -> str: ...
    def to_json_file(self, path: str | Path, /, *, indent: int | None = 4, sort_keys: bool = False) -> None: ...
    def __str__(self) -> str: ...    # f"<{cls}>{json.dumps(self.to_dict(), indent=4, ensure_ascii=False)}"
    def __repr__(self) -> str: ...   # delegates to __str__
```

### Behavior & notes for `Serial`

- **Field discovery (`keys()` and `items()`):**
  - **Dataclasses** (`@dataclass`, including `slots=True` and fields without defaults): `keys()` and `items()` use declared non-private `dataclasses.fields(...)` in declaration order (avoiding accidental evaluation of computed or throwing `@property` descriptors).
  - **Non-dataclasses:** `keys()` combines non-private class annotations across the MRO with non-private, non-callable class attributes and `@property` descriptors; `items()` combines public `self.__dict__` entries (including attributes assigned only in `__init__`) with `self.keys()`, skipping callables.
  - Private attributes starting with `_` (such as backing fields `_id`, `_data_origin`) are excluded.
- **Serialization failures in default `to_dict()`:** `to_dict(self)` stays zero-argument so subclasses can override `def to_dict(self)` without Liskov/Pylance override conflicts (`reportIncompatibleMethodOverride`). By default (`_strict_serialization: ClassVar[bool] = False`), non-serializable fields are skipped with a `lute` warning (`mlog.warning`) rather than silently dropped. Call `obj.to_strict_dict()` (works for both inherited and overridden `to_dict()` implementations) or set `_strict_serialization = True` on a subclass to raise `DataModelError` instead. Override `to_dict()` when custom schema mapping is required.
- **`slots=True` & `frozen=True` compatibility:** `cached_keys`, `_clear_cached_keys`, `__cls_name__`, and `__attr_label__` work on slotted and frozen dataclasses (caching in `self.__dict__` only when present).
- **`from_object_source`:** Accepts `Self`, any `SupportsToDict` object (calling `.to_dict()`), `Mapping`, or `str | bytes | os.PathLike` (via `from_json`).
- **`from_json` & `to_json_file`:** `from_json` accepts any `os.PathLike` (converting via `Path(os.fspath(src))`), raising `DataModelError` on read/decode errors or non-object JSON roots. `to_json_file` creates missing parent directories, writes UTF-8 with `ensure_ascii=False`, LF newlines, and a trailing `\n`, wrapping I/O or serialization errors in `DataModelError`.

```python
from dataclasses import dataclass
from typing import Any, Self, TypedDict
from pyqi import Json

class JobDict(TypedDict):
    name: str
    limit: int

@dataclass
class Job(Json.Serial[JobDict]):
    name: str
    limit: int

    @classmethod
    def from_dict(cls, data: JobDict | dict[str, Any], /) -> Self:
        return cls(name=data["name"], limit=data["limit"])

job = Job.from_object_source('{"name": "sync", "limit": 50}')
raw = job.to_json_string(indent=None)
```
