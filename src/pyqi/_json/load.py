"""
*`@file`* `_json/load`

*'load'* `json` values from `src: str | bytes | bytearray`
"""
import json
from lute import (LogMsg, annotate)
from typing import (Any, TypeVar)
from .types import (
    JsonObject, 
    JsonScalar, 
    JsonValue, 
    JsonArray,
    JsonRawSequence
)
T = TypeVar('T', bound=JsonScalar)

def sequence(src: JsonRawSequence, /, **kwargs) -> JsonValue:
    try:
        return json.loads(src, **kwargs)
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            src=annotate(src),
            kwargs=str(kwargs),
        )))
        raise


def object(src: JsonRawSequence, /, **kwargs) -> dict[str, Any]: # JsonObject
    try:
        value: JsonObject = json.loads(src, **kwargs)
        if not isinstance(value, dict):
            raise TypeError(LogMsg.bad_arg(
                value, "json.loads(src)", "Invalid JsonObject", dict
            ))
        return value
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            src=annotate(src),
            kwargs=str(kwargs),
        )))
        raise

def array(src: JsonRawSequence, /, **kwargs) -> list[Any]: # JsonArray:
    try:
        value: JsonArray = json.loads(src, **kwargs)
        if not isinstance(value, list):
            raise TypeError(LogMsg.bad_arg(
                value, "json.loads(src)", "value is not instanceof list", list
            ))
        return value
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            src=annotate(src),
            kwargs=str(kwargs),
        )))
        raise

def scalar(src: JsonRawSequence, expected_type: type[T], /, **kwargs) -> T:
    try:
        value: JsonValue = json.loads(src, **kwargs)
        if expected_type is int and isinstance(value, bool):
            raise TypeError(LogMsg.bad_arg(
                value, "json.loads(src)", "value is not an int", int
            ))
        if not isinstance(value, expected_type):
            raise TypeError(LogMsg.bad_arg(
                value, "json.loads(src)", 
                "value is not expected scalar type", expected_type
            ))
        return value
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            src=annotate(src),
            expected_type=str(expected_type),
            kwargs=str(kwargs),
        )))
        raise