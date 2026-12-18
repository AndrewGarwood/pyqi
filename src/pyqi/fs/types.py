"""
*`@file`* `fs/types.py`
"""
from __future__ import annotations as _annotations
from pathlib import Path
from typing import Any, Protocol, TypeAlias, Sequence, Literal, runtime_checkable
from typing_extensions import Buffer
from .._string._enum import BaseStrEnum
from enum import auto

StrPath: TypeAlias = str | Path
DataExt: TypeAlias = (Literal[
    ".json", 
    ".parquet", 
    ".tsv", 
    ".txt", 
    ".csv", 
    ".xlsx"
    ] 
    | str
)
TargetExt: TypeAlias = DataExt | Sequence[DataExt]
PathInput: TypeAlias = StrPath | Sequence[StrPath]


class RenameOperation(BaseStrEnum):
    PREPEND = auto()
    APPEND = auto()
    REPLACE = auto()

class ArchiveFormat(BaseStrEnum):
    """
    ```
    ZIP = ".zip"
    TAR = ".tar"
    TAR_GZ = ".tar.gz"
    TGZ = ".tgz"
    TAR_BZ2 = ".tar.bz2"
    TAR_XZ = ".tar.xz"
    GZ = ".gz" # (single file)
    BZ2 = ".bz2" # (single file)
    XZ = ".xz" # (single file)
    ```
    """
    ZIP = ".zip"
    TAR = ".tar"
    TAR_GZ = ".tar.gz"
    TGZ = ".tgz"
    TAR_BZ2 = ".tar.bz2"
    TAR_XZ = ".tar.xz"
    GZ = ".gz" # (single file)
    BZ2 = ".bz2" # (single file)
    XZ = ".xz" # (single file)


class SizeUnit(BaseStrEnum):
    BYTE = "B"
    KILOBYTE = "KB"
    MEGABYTE = "MB"
    GIGABYTE = "GB"
    TERRABYTE = "TB"

@runtime_checkable
class HashObject(Protocol):
    """
    *`@protocol`* `runtime_checkable`
    - b/c can't import `_Hash` or `HASH` from `hashlib`
    ```
    (type) _Hash = HASH
    # hash is an object used to calculate a checksum of a string of information.
    #Methods:
    update() # updates the current digest with an additional string
    digest() # return the current digest value
    hexdigest() # return the current digest as a string of hexadecimal digits
    copy() # return a copy of the current hash object
    ```
    """
    @property
    def digest_size(self) -> int: ...
    @property
    def block_size(self) -> int: ...
    @property
    def name(self) -> str: ...
    def copy(self) -> HashObject: ...
    def digest(self) -> bytes: ...
    def hexdigest(self) -> str: ...
    def update(self, obj: Buffer, /) -> None: ...

__all__ = [
    "StrPath", "DataExt", "TargetExt", "PathInput",
    "RenameOperation", "ArchiveFormat", "SizeUnit", "HashObject"
]