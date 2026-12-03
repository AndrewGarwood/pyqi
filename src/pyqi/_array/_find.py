"""
*`@file`* `_array/_find.py`
"""
from __future__ import annotations
from collections.abc import Iterable
from typing import (
    Any, Callable, Literal, TypeVar, overload
)
from lute import (LogMsg, annotate)

T = TypeVar('T')
_MISSING: Any = object()

@overload
def find(
    arr: Iterable[T],
    fn: Callable[[T], bool],
    /,
    *,
    unique: bool = False,
    strict: Literal[True],
) -> T: ...

@overload
def find(
    arr: Iterable[T],
    fn: Callable[[T], bool],
    /,
    *,
    unique: bool = False,
    strict: Literal[False] = False,
) -> T | None: ...

@overload
def find(
    arr: Iterable[T],
    fn: Callable[[T], bool],
    /,
    *,
    unique: bool = False,
    strict: bool = False,
) -> T | None: ...

def find(
    arr: Iterable[T],
    fn: Callable[[T], bool],
    /,
    *,
    unique: bool = False,
    strict: bool = False,
) -> T | None:
    """
    Returns the first element from `arr` that satisfies `fn`, or `None` if none match.
    - Short-circuits on the first match when `unique=False`, and on the second match when `unique=True`.
    - Raises `ValueError` if `strict=True` and no element matches, or if `unique=True` and more than one element matches.
    - Use `Array.filter()` instead want to collect all elements that satisfy `fn`.
    """
    match: Any = _MISSING
    for element in arr:
        if not fn(element):
            continue
        if not unique:
            return element
        if match is not _MISSING:
            raise ValueError(LogMsg(
                "Found multiple values satisfying filter function.",
                iterable_received=annotate(arr),
                fn_received=annotate(fn),
            ))
        match = element

    if match is _MISSING:
        if strict:
            raise ValueError(LogMsg(
                "No values satisfying filter function.",
                iterable_received=annotate(arr),
                fn_received=annotate(fn),
            ))
        return None
    return match


__all__ = ["find"]