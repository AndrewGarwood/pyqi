"""
*`@file`* `_json/read`

*'read'* `json` values from `path: str | Path`
"""
import json
from pathlib import Path
from lute import LogMsg, annotate
from typing import (Any, TypeVar, TypeAlias)
from .types import (
    JsonObject, 
    JsonScalar, 
    JsonValue, 
    JsonArray
)
T = TypeVar('T', bound=JsonScalar)

StrPath: TypeAlias = str | Path

def file(path: StrPath, /, **kwargs) -> JsonValue:
    try:
        with Path(path).open("r", encoding="utf-8") as f:
            return json.load(f, **kwargs)
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            path=annotate(path),
            kwargs=str(kwargs),
        )))
        raise

# TODO: maybe just return `Any` 
# b/c probably not computationally worth it doing SomeTypedDict(**Json.read_object(path))
# and would indicate that caller should verify/type guard etc.
def object(path: StrPath, /, **kwargs) -> Any: # JsonObject  | dict[str, Any]
    try:
        with Path(path).open('r', encoding="utf-8") as f:
            value: JsonObject = json.load(f, **kwargs)
        if not isinstance(value, dict):
            raise TypeError(LogMsg.bad_arg(
                value, "json.load(path)", "Invalid JsonObject", dict
            ))
        return value
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            path=annotate(path),
            kwargs=str(kwargs),
        )))
        raise

def array(path: StrPath, /, **kwargs) -> list[Any]: # JsonArray
    try:
        with Path(path).open('r', encoding="utf-8") as f:
            value: JsonArray = json.load(f, **kwargs)
        if not isinstance(value, list):
            raise TypeError(LogMsg.bad_arg(
                value, "json.load(path)", "value is not instanceof list", list
            ))
        return value
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            path=annotate(path),
            kwargs=str(kwargs),
        )))
        raise

def scalar(path: StrPath, expected_type: type[T], /, **kwargs) -> T:
    try:
        with Path(path).open('r', encoding="utf-8") as f:
            value: JsonValue = json.load(f, **kwargs)
        if expected_type is int and isinstance(value, bool):
            raise TypeError(LogMsg.bad_arg(
                value, "json.load(path)", "value is not an int", int
            ))
        if not isinstance(value, expected_type):
            raise TypeError(LogMsg.bad_arg(
                value, "json.load(path)", 
                "value is not expected scalar type", expected_type
            ))
        return value
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            path=annotate(path),
            expected_type=str(expected_type),
            kwargs=str(kwargs),
        )))
        raise