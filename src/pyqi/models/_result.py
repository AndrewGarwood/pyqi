"""
*`@file`* `models/_result`
"""

from __future__ import annotations
from typing import (Generic, TypeVar, Any)
from lute import LogMsg
from pyqi.utils import (export, HasDunderName)
from .._json import serialize as _json_serialize, SupportsToDict
from json import dumps

T = TypeVar("T")


def _serialize_safe(value: Any, /) -> Any:
    try:
        if isinstance(value, SupportsToDict):
            return value.to_dict()
        return _json_serialize(value)
    except Exception:
        return str(value)


class Result(Generic[T]):
    """
    `Result(Generic[T])`
    ```
    success: bool
    message: str | None
    data: T | None
    error: BaseException | object | None=None
    ```
    """
    source: str
    success: bool
    message: str | None
    data: T | None
    error: BaseException | object | None=None
    notes: list[Any]
    def __init__(self, 
        source: str | HasDunderName | None=None,
        data: T | None=None, 
        success: bool | None=None, 
        message: str | LogMsg | None=None, 
        error: BaseException | object | None=None,
        # *notes,
        **kwargs
    ):
        self.source = (
            source if isinstance(source, str) 
            else source.__name__ if source 
            else "[Result]"
        )
        self.success = (
            success if isinstance(success, bool) 
            else (
                True 
                if (data is not None) and not bool(error) 
                else False
            )
        )
        self.message = (
            None if message is None 
            else message if isinstance(message, str) 
            else message._format()
        )
        # self._result_timestamp = datetime.now()
        self.data = data
        self.error = error
        self.kwargs = kwargs
        self.notes = []# list(notes)

    def add_note(self, *note: Any) -> None:
        for item in note:
            self.notes.append(item)
        # self.notes.append(note)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            # "timestamp": self._result_timestamp.isoformat(),
            "success": self.success,
            "message": self.message,
            "data": None if self.data is None else _serialize_safe(self.data),
            "error": str(self.error) if self.error is not None else None,
            "notes": [_serialize_safe(n) for n in self.notes],
            "kwargs": {k: _serialize_safe(v) for k, v in self.kwargs.items()},
        }

    def __str__(self) -> str:
        return f"{self.__class__.__name__}<T>" + dumps(
            self.to_dict(), indent=4, ensure_ascii=False, default=str
        )
    
    @classmethod
    def ok(cls, 
        source: str | HasDunderName,
        /, 
        data: T | None = None,
        message: str | LogMsg | None = None,
        **kwargs
    ) -> Result[T]:
        return cls(
            source, 
            success=True, 
            message=message, 
            data=data, 
            error=None, 
            **kwargs
        )

    @classmethod
    def fail(
        cls,
        source: str | HasDunderName, 
        /,
        message: str | LogMsg | None = None,
        error: Exception | None = None,
        data: T | None = None,
        **kwargs
    ) -> Result[T]:
        return cls(
            source, 
            success=False, 
            message=message, 
            data=data, 
            error=error, 
            **kwargs
        )


__all__ = export(Result)