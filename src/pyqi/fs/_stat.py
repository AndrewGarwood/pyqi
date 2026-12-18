"""
*`@file`* `fs/_stat.py`
"""
from ._path import (StrPath, to_path)
from typing import Any, Callable, Literal, overload
from .types import SizeUnit, HashObject
from lute import LogMsg
from pyqi.utils.module import export
import hashlib

@overload
def get_digest(
    path: StrPath, 
    /, 
    digest: (str | Literal['sha256'] | Callable[[], HashObject]),
    *,
    hex: Literal[True] = True
) -> str: ...

@overload
def get_digest(
    path: StrPath, 
    /, 
    digest: (str | Literal['sha256'] | Callable[[], HashObject]),
    *,
    hex: Literal[False]
) -> HashObject: ...

def get_digest(
    path: StrPath, 
    /, 
    digest: (str | Literal['sha256'] | Callable[[], HashObject]),
    *,
    hex: bool = True
) -> str | HashObject:
    """
    - *`@param`* `digest` `"must either be a hash algorithm name as a str, a hash constructor, or a callable that returns a hash object"`
    - *`@returns`* `hashlib.file_digest(resolved_src, digest).hexdigest()`
    """
    path = to_path(path)
    with path.open('rb') as f:
        d = hashlib.file_digest(f, digest)
        return d.hexdigest() if hex else d


def format_bytestr(num_bytes: int, /) -> str:
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(num_bytes)
    for unit in SizeUnit.values():
        if size < 1024.0 or unit == units[-1]:
            return f"{size:.2f} {unit}"
        size = size / 1024.0
    raise RuntimeError(f"{format_bytestr.__name__} Unreachable")

def size_of_file(path: StrPath, /) -> int:
    return to_path(path).stat().st_size


def size_of_dir(dir: StrPath, /) -> int:
    try:
        dir = to_path(dir)
        if (not dir.is_dir()): 
            raise ValueError(f"Provided path is not a directory")
        return sum(
            p.stat().st_size
            for p in dir.rglob("*")
            if p.is_file()
        )
    except Exception as e:
        raise RuntimeError(LogMsg.err(
            e,
            f"Faild to compute size of directory content",
            dir=str(dir)
        )) from e


def size_of(path: StrPath, /) -> int:
    try:
        path = to_path(path)
        return (
            size_of_dir(path) if path.is_dir() 
            else size_of_file(path)
        )
    except Exception as e:
        raise RuntimeError(LogMsg.err(e)) from e

def get_stat(path: StrPath, /):
    path = to_path(path)
    if (not path.exists()):
        raise FileNotFoundError(LogMsg(
            f"No file or directory found at given path",
            path=str(path)
        ))
    return path.stat()


__all__ = export(
    get_digest, 
    format_bytestr, 
    size_of_file, 
    size_of_dir, 
    size_of, 
    get_stat
)