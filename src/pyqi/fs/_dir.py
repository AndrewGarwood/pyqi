"""
*`@file`* `fs/_dir.py`
"""
import time, shutil, os
from pathlib import Path
from pyqi.utils.module import export
from lute import get_logger, LogMsg
from ._path import (to_path, is_dir)
from .types import (StrPath)

mlog = get_logger(__file__)

def ensure_exists(path: StrPath, /, parents=True, exist_ok=True) -> bool:
    """ 
    `if not is_dir(path): path.mkdir(parents=parents, exist_ok=exist_ok)` 
    - *`@returns`* `created (bool)` whether dir was made or not
    """
    path = to_path(path)
    created = not is_dir(path)
    if created:
        path.mkdir(parents=parents, exist_ok=exist_ok)
    return created

def is_writable(
    path: StrPath, 
    /,
    mkdir: bool=True
) -> bool: 
    """
    *`@param`* `path (StrPath)` filepath from which to derive parent 
    or the parent dir itself
    """
    try:
        path = to_path(path)
        _dir = path if path.is_dir() else path.parent
        if mkdir:
            ensure_exists(_dir)
        elif not is_dir(_dir):
            raise FileNotFoundError(LogMsg(
                f"Directory does not exist",
                _dir=_dir,
            ))
        test_path = (
            path.joinpath("fs.write_test.tmp") if path.is_dir() 
            else path.with_name(f"{path.stem}.write_test.tmp")
        )
        try:
            test_path.write_text("test", encoding="utf-8")
            test_path.unlink()
            return True
        except Exception as e:
            raise PermissionError(LogMsg(
                f"({type(e)}) Cannot write to output directory: {_dir}", 
                error=str(e)
            )) from e
    except Exception as e:
        mlog.warning(LogMsg.err(
            error=e,
            is_permission_error=isinstance(e, PermissionError),
            path=str(path),
            mkdir=mkdir
        ))
        return False


def empty(dir: StrPath, /):
    """ 
    - clear dir contents
    - *`@returns`* `bool` = whether `dir` is empty after removing content
        - `False` if `dir` is not a directory
    """
    dir = to_path(dir)
    if (not dir.is_dir()): 
        return False
    for item in dir.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else: 
            item.unlink()
    time.sleep(1)
    return (not os.listdir(dir))

def ls(dir: StrPath, /) -> list[str]:
    """
    - *`@returns`* `os.listdir(dir)`
    - *`@raises`* `ValueError` if `dir` is not a directory
    """
    dir = to_path(dir)
    if not dir.is_dir():
        raise ValueError(LogMsg(
            f"Invalid directory path",
            path=str(dir), 
            is_dir=False
        ))
    return os.listdir(dir)

def is_empty(dir: StrPath) -> bool:
    """
    - *`@returns`* `not ls(dir)`
    - *`@raises`* `ValueError` if `dir` is not a directory
    """
    return not ls(dir)

def copy(
    src: StrPath, 
    dst_parent: StrPath | None=None,
    /,
    name: str | None=None,
    copy_suffix: str = " - Copy({i})"
) -> Path:
    
    src = to_path(src)
    if not src.is_dir():
        raise ValueError(LogMsg(
            f"Invalid directory path",
            src=str(src), 
            is_dir=False
        ))
    dst_parent = to_path(dst_parent) if dst_parent else src.parent
    name = name or src.name
    target = dst_parent.joinpath(name)
    if target.exists():
        i = 1
        while True:
            candidate = dst_parent.joinpath(f"{name}{copy_suffix.format(i)}")
            if not candidate.exists():
                target = candidate
                break
            i += 1
    shutil.copytree(src, target)
    return target

def move(src: StrPath, dst: Path, /,):
    """
    - wrapper for `shutil.move()`
    - *`@raises`* `FileExistsError` if `dst` is an existing directory or file
    """
    src = to_path(src)
    if not src.is_dir():
        raise ValueError(LogMsg(
            f"Invalid directory path",
            src=str(src), 
            is_dir=False
        ))
    dst = to_path(dst)
    if (dst.exists()):
        raise FileExistsError(LogMsg(
            f"Unable to move directory because destination already exists",
            src=str(src),
            dst=str(dst),
            is_dir=dst.is_dir(),
            is_file=dst.is_file()
        ))
    shutil.move(src, dst)
    return dst


__all__ = export(
    ensure_exists, 
    is_writable, 
    is_empty,
    empty, 
    copy,
    ls,
    move
)