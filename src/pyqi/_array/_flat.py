"""
*`@file`* `_array/_flat`
"""
from __future__ import annotations
from itertools import chain
from collections.abc import (Iterable, Mapping)
from typing import (
    Any, TypeVar,
)
from ..types import (is_atomic)
from ..utils.module import export

T = TypeVar('T')

def flat1(arr: Iterable[Iterable[T]], /) -> list[T]:
    """ *`@returns`* `list(chain.from_iterable(arr))` """
    return list(chain.from_iterable(arr))

def flat(
    arr: Iterable[Any], 
    /,
    depth: int = 1, 
) -> list[Any]:
    if depth <= 0:
        return list(arr)
    result: list[Any] = []
    for item in arr:
        if can_flatten(item):
            result.extend(flat(item, depth - 1))
        else:
            result.append(item)
    return result

def flatten_all(arr: Iterable[Any], /) -> list[Any]:
    result: list[Any] = []
    for item in arr:
        if can_flatten(item):
            result.extend(flatten_all(item))
        else:
            result.append(item)
    return result


def can_flatten(value: object, /) -> bool:
    return (
        isinstance(value, Iterable)
        and not is_atomic(value)
        and not isinstance(value, Mapping)
    )

__all__ = export(flat, flat1, flatten_all, can_flatten)