"""
*`@file`* `validation/require/_string`
"""

from typing import (TypeVar)
from lute import LogMsg
from pyqi.utils.module import export
from .. import guard

StringT = TypeVar('StringT', bound=str)


def non_empty_string(
    value: StringT, 
    /,
    name: str='arg',
) -> StringT:
    if (not guard.is_non_empty_string(value)):
        raise ValueError(LogMsg.bad_arg(
            value, name, "Non-empty string is required", str
        ))
    return value
        
__all__ = export(
    non_empty_string
)
