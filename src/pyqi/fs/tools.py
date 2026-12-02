"""
*`@file`* `fs/tools`
"""
from pyqi.utils.module import export
from .types import StrPath
from ._path import to_path
from . import _dir as directory
from lute import LogMsg

def delete(path: StrPath, /, *, missing_ok: bool=True) -> None:
    """
    unlink file or empty then remove directory at given `path`
    """
    p = to_path(path)
    if not p.exists():
        if (not missing_ok):
            raise FileNotFoundError(LogMsg(
                f"No file or directory found at given path",
                path=str(path)
            ))
        return None
    if p.is_dir():
        if (not directory.is_empty(p)):
            emptied = directory.empty(p)
            if not emptied:
                raise RuntimeError(LogMsg(
                    f"Failed to delete contents of directory at given path",
                    path=str(path)
                ))
        p.rmdir()
    elif p.is_file():
        p.unlink()
    else: # probably never reach this?
        raise ValueError(LogMsg(
            f"Invalid path (not a directory or file)",
            path=str(path)
        ))
    return None

__all__ = export(
    delete,
)