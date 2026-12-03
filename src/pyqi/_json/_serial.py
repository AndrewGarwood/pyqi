"""
*`@file`* `_json/serial.py`
- TODO: should use pydantic
"""
from __future__ import annotations
import dataclasses
import json
import os
from os import PathLike
from enum import Enum
from datetime import date, datetime, time
from pathlib import Path
from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import (Any, ClassVar, TypeVar, Self, Generic, TypeGuard, TypeAlias, cast)
# from pydantic import BaseModel
from lute import LogMsg, get_logger
from .types import (JsonDict, JsonValue, is_json_value, SupportsToDict)
from ..types import is_primitive
from .. import _array as Array
from ..utils import safe
from ..utils import export

mlog = get_logger(__file__)

T = TypeVar("T", bound=(Mapping))

def is_serializeable(value: Any, /) -> TypeGuard[JsonValue | Serial]:
    return (isinstance(value, Serial) or is_json_value(value))

def serialize(value: Any, /) -> JsonValue:
    if isinstance(value, Serial):
        return value.to_dict()
    if isinstance(value, SupportsToDict):
        return serialize(value.to_dict())
    if is_primitive(value):
        return value
    if isinstance(value, PathLike):
        fspath = os.fspath(value)
        return (
            fspath.decode("utf-8", errors="replace") if isinstance(fspath, bytes) 
            else fspath
        )
    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    if isinstance(value, Enum):
        return serialize(value.value)
    if Array.isArray(value):
        return Array.map(value, serialize)
    if isinstance(value, Mapping):
        return {
            (k if isinstance(k, str) else str(k)): serialize(v)
            for k, v in value.items()
        }
    raise DataModelError(LogMsg(
        f"Unable to serialize value: {type(value).__name__=}"
    ))

class DataModelError(ValueError):
    """Raised when model deserialization or serialization fails."""


class Serial(ABC, Generic[T]):
    """
    `ABC, Generic[T],` 
    - where `T = TypeVar("T", bound=(Mapping))`
    ```
    @abstractmethod 
    def from_dict(cls, data: JsonDict[T],/) # must overwrite
    
    def to_dict(self) -> JsonDict[T] # recommended overwrite
    ```
    """

    _strict_serialization: ClassVar[bool] = False

    @classmethod
    def keys(cls) -> tuple[str, ...]:
        """
        Return public field/attribute names for `cls`.
        - For dataclasses: returns declared non-private dataclass field names in order.
        - For non-dataclasses: combines non-private class annotations across the MRO
            with non-private, non-callable class attributes and `@property` descriptors.
        """
        if dataclasses.is_dataclass(cls):
            return tuple(
                f.name for f in dataclasses.fields(cls)
                if not f.name.startswith("_") and not _is_builtin_prop(f.name)
            )
        seen: list[str] = []
        seen_set: set[str] = set()
        for base in reversed(cls.__mro__):
            if base in (Serial, ABC, Generic, object):
                continue
            for k in getattr(base, "__annotations__", ()):
                if k.startswith("_") or _is_builtin_prop(k) or k in seen_set:
                    continue
                seen.append(k)
                seen_set.add(k)
        for k in dir(cls):
            if k.startswith("_") or _is_builtin_prop(k) or k in seen_set:
                continue
            if callable(safe.readattr(cls, k)):
                continue
            seen.append(k)
            seen_set.add(k)
        return tuple(seen)

    @property
    def cached_keys(self) -> tuple[str, ...]:
        """
        *`@returns`* `self.keys()` (cached in `self.__dict__` when available; safe for `slots=True`).
        """
        d = getattr(self, "__dict__", None)
        if d is not None and "cached_keys" in d:
            return d["cached_keys"]
        result = self.keys()
        if d is not None:
            d["cached_keys"] = result
        return result

    def _clear_cached_keys(self) -> None:
        d = getattr(self, "__dict__", None)
        if d is not None:
            d.pop("cached_keys", None)

    def reload_cached_keys(self) -> None:
        self._clear_cached_keys()
        _ = self.cached_keys

    def items(self) -> tuple[tuple[str, Any | None], ...]:
        """
        *`@returns`* tuple of `(key, value)` pairs for public fields/attributes on `self`.
        - For dataclasses: uses `self.keys()` (public dataclass fields).
        - For non-dataclasses: combines public `self.__dict__` entries with `self.keys()`.
        """
        if dataclasses.is_dataclass(self):
            attr_names: list[str] = list(self.keys())
        else:
            attr_names = []
            seen: set[str] = set()
            inst_dict = getattr(self, "__dict__", None)
            if inst_dict is not None:
                for k in inst_dict:
                    if k.startswith("_") or _is_builtin_prop(k) or k in seen:
                        continue
                    attr_names.append(k)
                    seen.add(k)
            for k in self.keys():
                if k not in seen:
                    attr_names.append(k)
                    seen.add(k)
        r: list[tuple[str, Any | None]] = []
        for k in attr_names:
            v = safe.readattr(self, k)
            if callable(v):
                continue
            r.append((k, v))
        return tuple(r)

    @classmethod
    @abstractmethod
    def from_dict(
        cls,
        data: JsonDict[T],
        /,
    ) -> Self:
        """`@abstract` Construct an instance from mapping data."""
        raise NotImplementedError

    def _serialize_fields(self, *, strict: bool = False) -> JsonDict[T]:
        result: dict[str, Any] = {}
        for k, v in self.items():
            try:
                result[k] = serialize(v)
            except Exception as e:
                if strict:
                    raise DataModelError(LogMsg.err(
                        e,
                        f"Failed to serialize field '{k}' on {self.__cls_name__}",
                    )) from e
                mlog.warning(LogMsg.err(
                    e,
                    f"Skipping non-serializable field '{k}' on {self.__cls_name__}",
                ))
        return result

    def to_dict(self) -> JsonDict[T]:
        """
        Return a JSON-compatible dictionary.
        - Uses `self._strict_serialization` (default `False`: logs a warning and
            skips non-serializable fields; set `_strict_serialization = True` on a
            subclass or call `to_strict_dict()` to raise `DataModelError` instead).
        """
        return self._serialize_fields(strict=self._strict_serialization)

    def to_strict_dict(self) -> JsonDict[T]:
        """
        Return a strictly JSON-serializable dictionary, raising `DataModelError`
        if any field or value cannot be serialized.
        """
        if type(self).to_dict is Serial.to_dict:
            return self._serialize_fields(strict=True)
        return cast(JsonDict[T], serialize(self.to_dict()))

    @classmethod
    def from_json(cls, src: str | bytes | Path | PathLike[str], /) -> Self:
        """
        Construct an instance from a JSON string, bytes, or file path.

        - `PathLike` objects are interpreted as file paths.
        - `str` and `bytes` are interpreted as JSON text (i.e. stringified JSON).
        """
        try:
            if isinstance(src, PathLike):
                with Path(os.fspath(src)).open(mode="r", encoding="utf-8") as file:
                    data = json.load(file)
            else:
                data = json.loads(src)
        except (OSError, UnicodeError, json.JSONDecodeError) as e:
            raise DataModelError(LogMsg.err(
                e,
                f"Could not load {cls.__name__} JSON from {type(src)=}"
            )) from e
        if not isinstance(data, dict):
            raise DataModelError(LogMsg(
                f"{cls.__name__} requires a JSON object; "
                f"received {type(data).__name__}"
            ))
        return cls.from_dict(cast(T, data))

    @classmethod
    def from_object_source(cls, src: Self | ObjectSource[T], /) -> Self:
        """ 
        - *`@param`* 
        `src (Self | ObjectSource[T] = Self | SupportsToDict[T@ObjectSource] | T@ObjectSource 
        | dict[str, Any] | str | Path | PathLike | bytes)`
        """
        if isinstance(src, cls):
            return src
        if isinstance(src, SupportsToDict):
            return cls.from_dict(cast(T, src.to_dict()))
        if isinstance(src, Mapping):
            return cls.from_dict(cast(T, src))
        if isinstance(src, (str, PathLike, bytes)):
            return cls.from_json(src)
        
        raise TypeError(LogMsg.bad_arg(
            src, 
            "Serial.from_object_source(..., <src: ObjectSource[T]>)",
            "Unable to construct Serial class from source value",
            str, Path, PathLike, bytes, Serial, SupportsToDict, dict, Mapping, cls
        ))

    @classmethod
    def from_json_file(
        cls,
        path: str | Path,
        /,
    ) -> Self:
        """
        *`@returns`* `cls.from_json(Path(path))`
        """
        return cls.from_json(Path(path))

    def to_json_string(
        self,
        *,
        indent: int | None = 4,
        sort_keys: bool = False,
    ) -> str:
        try:
            return json.dumps(
                self.to_dict(),
                indent=indent,
                sort_keys=sort_keys,
                ensure_ascii=False,
            )
        except (TypeError, ValueError) as e:
            raise DataModelError(LogMsg.err(e,
                f"Could not serialize {type(self).__name__}"
            )) from e

    def to_json_file(
        self,
        path: str | Path,
        /,
        *,
        indent: int | None = 4,
        sort_keys: bool = False,
    ) -> None:
        resolved_path = Path(path)

        try:
            resolved_path.parent.mkdir(parents=True, exist_ok=True)
            with resolved_path.open(
                mode="w",
                encoding="utf-8",
                newline="\n",
            ) as file:
                json.dump(
                    self.to_dict(),
                    file,
                    indent=indent,
                    sort_keys=sort_keys,
                    ensure_ascii=False,
                )
                file.write("\n")
        except (OSError, TypeError, ValueError) as e:
            raise DataModelError(LogMsg.err(e,
                f"Could not write {type(self).__name__} "
                f"to {resolved_path}",
            )) from e
        
    def __str__(self) -> str:
        return (
            f"<{self.__class__.__name__}>" 
            + json.dumps(self.to_dict(), indent=4, ensure_ascii=False)
        )

    def __repr__(self) -> str: 
        return self.__str__()

    def __attr_label__(self, attr: str, /) -> str:
        """ 
        *`@returns`* `f"{self.__class__.__name__}.{attr}"`
        """
        return f"{self.__cls_name__}.{attr}"

    @property
    def __cls_name__(self) -> str:
        return self.__class__.__name__

def _is_builtin_prop(value: str, /) -> bool:
    """
    *`@returns`* `(value in _PROPS_TO_IGNORE or is_dunder_prop(value))`
    - `_PROPS_TO_IGNORE set<str>`
    """
    return (value in _PROPS_TO_IGNORE or is_dunder_prop(value))

_PROPS_TO_IGNORE: set[str] = set([
    '_is_protocol',
    '__annotations__', 
    '__class__', 
    '__delattr__', 
    '__dict__', 
    '__dir__', 
    '__doc__', 
    '__eq__', 
    '__format__', 
    '__ge__', 
    '__getattribute__', 
    '__getstate__', 
    '__gt__', 
    '__hash__', 
    '__init__', 
    '__init_subclass__',
    '__le__',
    '__lt__', 
    '__module__', 
    '__ne__', 
    '__new__', 
    '__reduce__', 
    '__reduce_ex__', 
    '__repr__', 
    '__setattr__', 
    '__sizeof__', 
    '__str__', 
    '__subclasshook__', 
    '__weakref__', 
    '_abc_impl',
    'cached_keys',
])

def is_dunder_prop(value: str, /) -> bool:
    return (
        len(value) > 4 
        and value.startswith("__") 
        and value.endswith("__")
    )


ObjectSource: TypeAlias = (
    SupportsToDict[T] 
    | JsonDict[T] 
    | str 
    | Path
    | bytes 
)

__all__ = export(
    Serial, 
    serialize, 
    is_serializeable, 
    DataModelError, 
    "ObjectSource"
)