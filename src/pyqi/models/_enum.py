"""
*`@file`* `models/_enum`
"""
from __future__ import annotations
from functools import cache
from enum import (Enum, StrEnum, IntEnum)
from typing import (Any, Generic, TypeVar, Self, TypeGuard)
from lute import LogMsg, annotate
from ..utils import export



# ============================================================================
# Enum with metadata
# ============================================================================
ValueT = TypeVar("ValueT", bound=(str | int))
""" `constraints: str, int` """
MetaT = TypeVar("MetaT") # , bound=object
# """ `constraints: object` """

class MetaEnum(Generic[ValueT, MetaT], Enum):
    """
    *`@extends`* `Generic[ValueT, MetaT], Enum`

    Base class for enums declared as:
    ```
    MEMBER = (value, metadata)
    ```
    - The first tuple element becomes the enum's canonical `.value`.
    - The second tuple element is exposed as `.meta`.
    """
    _value_: ValueT
    meta: MetaT
    def __new__(
        cls,
        value: ValueT,
        meta: MetaT,
    ) -> Self:
        member = object.__new__(cls)
        member._value_ = value
        member.meta = meta
        return member
    
    # @classmethod
    # def __getitem__(cls, name: str | tuple[ValueT, MetaT]) -> Self:
    #     return cls[name] if isinstance(name, str) else cls.from_value(name[0])

    @classmethod
    def from_value(cls, value: ValueT, /,) -> Self:
        """ *`@returns`* `cls(value)` """
        return cls(value)

    @classmethod
    def try_from_value(
        cls,
        value: ValueT,
        /,
    ) -> Self | None:
        try: return cls(value)
        except ValueError: return None

    @classmethod
    def members(cls) -> tuple[Self, ...]:
        """ *`@returns`* `tuple(cls)` """
        return tuple(cls)
    
    @classmethod
    def names(cls) -> tuple[str, ...]:
        """ 
        *`@returns`* `tuple(m.name for m in cls)` 
        """
        return tuple(m.name for m in cls)

    @classmethod
    def keys(cls) -> tuple[str, ...]: 
        """ 
        *`@returns`* `tuple(m.name for m in cls)` 
        """
        return cls.names()

    @classmethod
    def contains(cls, key: str) -> bool:
        return key in cls.__members__

    @classmethod
    def values(cls) -> tuple[ValueT, ...]:
        """ 
        *`@returns`* `tuple[ValueT, ...] = tuple(m.value for m in cls)` 
        """
        return tuple(m.value for m in cls)

    @classmethod
    def meta_values(cls) -> tuple[MetaT, ...]:
        """ 
        *`@returns`* `tuple(m.meta for m in cls)` 
        """
        return tuple(m.meta for m in cls)

    @classmethod
    def items(cls) -> tuple[tuple[str, Self], ...]:
        """ 
        *`@returns`* `tuple[tuple[str, Self], ...] = tuple((m.name, m) for m in cls)` 
        - `len(cls.items()[i]) == 2`
        - `cls.items()[i][0] (str)` key/name
        - `cls.items()[i][1] (MetaEnum[ValueT, MetaT]) { value: ValueT; meta: MetaT }`
        """
        return tuple((m.name, m) for m in cls)

    @classmethod
    def value_items(cls) -> tuple[tuple[str, ValueT], ...]:
        """
        *`@returns`* `tuple((m.name, m.value) for m in cls)` 
        - `len(cls.value_items()[i]) == 2`
        - `cls.value_items()[i][0] (str)` = key/name
        - `cls.value_items()[i][1] (ValueT)` = canonical value
        """
        return tuple((m.name, m.value) for m in cls)
    
    @classmethod
    def full_items(cls) -> tuple[tuple[str, ValueT, MetaT], ...]:
        """
        *`@returns`* `tuple((m.name, m.value, m.meta) for m in cls)` 
        - `len(cls.full_items()[i]) == 3`
        - `cls.full_items()[i][0] (str)` = key/name
        - `cls.full_items()[i][1] (ValueT)` = canonical value
        - `cls.full_items()[i][2] (MetaT)` = metadata object
        """
        return tuple((m.name, m.value, m.meta) for m in cls)

    @classmethod
    def meta_items(cls) -> tuple[tuple[str, MetaT], ...]:
        """
        *`@returns`* `tuple((m.name, m.meta) for m in cls)` 
        - `len(cls.meta_items()[i]) == 2`
        - `cls.meta_items()[i][0] (str)` = key/name
        - `cls.meta_items()[i][1] (MetaT)` = metadata object
        """
        return tuple((m.name, m.meta) for m in cls)


"""
I'd prefer BaseStrEnum and BaseIntEnum both inherit from BaseEnum<ValueT>, 
but type hint no bueno. at least for 3.11
"""
# ============================================================================
# StrEnum
# ============================================================================
class BaseStrEnum(StrEnum):
    """
    `name = <string>`
    - applies `@functools.cache` decorator 
    to class methods: `members, names, keys, values`
    """
    
    @classmethod
    @cache
    def members(cls) -> tuple[Self, ...]:
        """ 
        - *`@returns`* `tuple(cls)` 
        """
        return tuple(cls)
    
    @classmethod
    @cache
    def names(cls) -> tuple[str, ...]:
        """ 
        - *`@returns`* `tuple(m.name for m in cls)` 
        """
        return tuple(m.name for m in cls)

    @classmethod
    @cache
    def keys(cls) -> tuple[str, ...]: 
        """ 
        - *`@returns`* `tuple(m.name for m in cls)` 
        """
        return cls.names()

    @classmethod
    @cache
    def values(cls, unique: bool=True) -> tuple[str, ...]:
        """ 
        - *`@returns`* 
        `tuple(m.value for m in cls)` (deduplicated in declaration order when `unique=True`)
        """
        return (
            tuple(m.value for m in cls) if not unique
            else tuple(dict.fromkeys(m.value for m in cls))
        )

    @classmethod
    def get(cls, key: str, /) -> Self:
        """ *`@returns`* `cls[key]` """
        return cls[key]

    @classmethod
    def from_value(cls, value: str, /) -> Self:
        return cls(value)

    @classmethod
    def contains(cls, key: str, /) -> bool:
        """ 
        *`@returns`* `key in cls.__members__`
        - `type(cls.__members__)` = `MappingProxyType[str, BaseStrEnum*]*`
        """
        return key in cls.__members__

    @classmethod
    def can_resolve(cls, item: str, /) -> bool:
        if (isinstance(item, cls)):
            return True
        try:
            _ = cls[item]
            return True
        except KeyError:
            try:
                _ = cls(item)
                return True
            except Exception:
                return False

    @classmethod
    def resolve(cls, item: str | Self, /) -> Self:
        """ *`@raises`* `ValueError` if `item` is not member, key, or value """
        if (isinstance(item, cls)):
            return item
        try: 
            return cls.get(item)
        except Exception as ke:
            try: 
                return cls(item)
            except Exception as ve:
                raise ValueError(LogMsg(
                    f"Unable to resolve item to {cls.__name__}",
                    expected=f"cls | str (element of cls.keys() or cls.values())",
                    received=annotate(item),
                    key_error=annotate(ke),
                    value_error=annotate(ve)
                )) from ve

    @classmethod
    def try_resolve(cls, item: str | Self, /) -> Self | None:
        try: return cls.resolve(item)
        except Exception: return None

# ============================================================================
# IntEnum
# =============================================================================
class BaseIntEnum(IntEnum):
    """
    `name = <int>`
    - applies `@functools.cache` decorator 
    to class methods: `members, names, keys, values`
    """
    
    @classmethod
    @cache
    def members(cls) -> tuple[Self, ...]:
        """ 
        - *`@returns`* `tuple(cls)` 
        """
        return tuple(cls)
    
    @classmethod
    @cache
    def names(cls) -> tuple[str, ...]:
        """ 
        - *`@returns`* `tuple(m.name for m in cls)` 
        """
        return tuple(m.name for m in cls)

    @classmethod
    @cache
    def keys(cls) -> tuple[str, ...]: 
        """ 
        - *`@returns`* `tuple(m.name for m in cls)` 
        """
        return cls.names()

    @classmethod
    @cache
    def values(cls, unique: bool=True) -> tuple[int, ...]:
        """ 
        - *`@returns`* 
        `tuple(m.value for m in cls)` (deduplicated in declaration order when `unique=True`)
        """
        return (
            tuple(m.value for m in cls) if not unique
            else tuple(dict.fromkeys(m.value for m in cls))
        )

    @classmethod
    def get(cls, key: str, /) -> Self:
        """ *`@returns`* `cls[key]` """
        return cls[key]

    @classmethod
    def from_value(cls, value: int, /) -> Self:
        if isinstance(value, bool):
            raise ValueError(LogMsg.bad_arg(value, "value", "bool is not a valid IntEnum value", int))
        return cls(value)

    @classmethod
    def contains(cls, key: str, /) -> bool:
        """ *`@returns`* `key in cls.__members__` """
        return key in cls.__members__

    @classmethod
    def resolve(cls, item: str | int | Self, /) -> Self:
        """ *`@raises`* `ValueError` if `item` is not member, key, or value (rejects `bool`) """
        if isinstance(item, cls):
            return item
        if isinstance(item, bool):
            raise ValueError(LogMsg(
                f"Unable to resolve bool to {cls.__name__}",
                expected="cls | str (element of cls.keys()) | int (element of cls.values())",
                received=annotate(item),
            ))
        try:
            return cls(item) if isinstance(item, int) else cls[item]
        except Exception as e:
            raise ValueError(LogMsg(
                f"Unable to resolve item to {cls.__name__}",
                expected="cls | str (element of cls.keys()) | int (element of cls.values())",
                received=annotate(item),
                error=annotate(e)
            )) from e

    @classmethod
    def try_resolve(cls, item: str | int | Self, /) -> Self | None:
        try: return cls.resolve(item)
        except Exception: return None


    @classmethod
    def can_resolve(cls, item: str | int | Self, /) -> bool:
        if isinstance(item, cls):
            return True
        if isinstance(item, bool):
            return False
        try:
            _ = cls(item) if isinstance(item, int) else cls[item]
            return True
        except Exception:
            return False


__all__ = export(MetaEnum, BaseStrEnum, BaseIntEnum)