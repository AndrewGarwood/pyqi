"""
*`@file`* `fs/_search.py`
""" 
import os
from pathlib import Path
from typing import (Callable, Literal, overload)
from lute import LogMsg, annotate
from .types import (StrPath, TargetExt)
from ._path import (to_path, has_target_ext, normalize_ext_input)
from .. import (_array as Array, _dt as dt)
from pyqi.utils.module import export

def get_directory_files(
    dir: StrPath, 
    target_ext: TargetExt | None=None, 
    recursive: bool=False, 
    filter_fn: Callable[[str], bool] | None=None,
    *,
    match_on: Literal["name", "stem", "either"] = "either",
) -> list[Path]: # , exclude_dirs: list[str]=['.archive']
    target_files: list[Path] = []
    dir = to_path(dir)
    for root, _, files in os.walk(dir):
        for f in files:
            invalid_ext = bool(target_ext) and not has_target_ext(f, target_ext)
            if invalid_ext:
                continue
            _path = Path(root).joinpath(f)
            if filter_fn:
                _candidates = (
                    [_path.stem] if match_on == "stem" 
                    else [_path.name] if match_on == "name" 
                    else [_path.stem, _path.name]
                )
                if not Array.some(_candidates, filter_fn):
                    continue
            target_files.append(_path)
        if not recursive:
            break
    return target_files


@overload
def find_file(
    parent: StrPath, 
    /,
    target_ext: TargetExt | None=None, 
    recursive: bool=False, 
    filter_fn: Callable[[str], bool] | None=None,
    *,
    require_unique: bool=True,
    _raise_on_missing: Literal[False]
) -> Path | None: ...

@overload
def find_file(
    parent: StrPath, 
    /,
    target_ext: TargetExt | None=None, 
    recursive: bool=False, 
    filter_fn: Callable[[str], bool] | None=None,
    *,
    require_unique: bool=True,
    _raise_on_missing: Literal[True] = True
) -> Path: ...


def find_file(
    parent: StrPath, 
    /,
    target_ext: TargetExt | None=None, 
    recursive: bool=False, 
    filter_fn: Callable[[str], bool] | None=None,
    *,
    require_unique: bool = True,
    _raise_on_missing: bool = True
):
    try:
        candidates = get_directory_files(parent, target_ext, recursive, filter_fn)
        if not candidates:
            if _raise_on_missing:
                raise FileNotFoundError(f"Found 0 files that match parameters")
            return None
        if require_unique and len(candidates) > 1:
            raise RuntimeError(
                f"Found multiple ({len(candidates)}) files & {require_unique=}"
            )
        return candidates[0]
    except FileNotFoundError as e:
        e.add_note(str(LogMsg("context: ",
            parent=str(parent),
            target_ext=str(target_ext),
            recursive=recursive,
        )))
        raise e
    except Exception as e:
        raise RuntimeError(LogMsg.err(
            e,
            parent=str(parent),
            target_ext=str(target_ext),
            recursive=recursive,
        )) from e


def find_dir(
    parent: StrPath,  
    recursive: bool=False,
    filter_fn: Callable[[str], bool] | None=None,
) -> list[Path]:
    parent = to_path(parent)
    target_dirs: list[Path] = []
    for root, dirs, _ in os.walk(parent):
        filtered = Array.filter(dirs, filter_fn) if filter_fn else dirs
        target_dirs.extend(Path(root).joinpath(d) for d in filtered)
        if not recursive:
            break
    return target_dirs

def get_child_directories(
    parent: StrPath,
    /,
    filter_fn: Callable[[str], bool] | None=None,
) -> list[Path]:
    """
    *`@note`* only gets direct descendant of parent for now. i.e. no grandchildren
    """
    parent = to_path(parent)
    if not parent.is_dir():
        return []
    return [
        entry for entry in parent.iterdir()
        if entry.is_dir() and (not filter_fn or filter_fn(entry.name))
    ]


#TODO: maybe try rm fmt as param of the timesorted functions and use dateutil parse instead
# or require/assume that filter_fn handles narrowing to dated paths 

def get_most_recent_dir(
    parent: StrPath,
    /,
    get_date_str: Callable[[str], str]=lambda x: x[:10],
    filter_fn: Callable[[str], bool] | None=None,
) -> Path:
    return get_timesorted_directories(
        parent, 
        get_date_str=get_date_str, 
        filter_fn=filter_fn, 
        descending=True
    )[0]

def get_timesorted_directories(
    parent: StrPath,
    /,
    get_date_str: Callable[[str], str]=lambda x: x[:10],
    filter_fn: Callable[[str], bool] | None=None,
    descending: bool=True,
) -> list[Path]:
    parent = to_path(parent)
    if not parent.is_dir():
        raise FileNotFoundError(LogMsg(
            "Parent directory does not exist",
            parent=str(parent)
        ))
    dated_dirs: list[tuple[Path, dt.date]] = []
    for entry in get_child_directories(parent, filter_fn=filter_fn):
        try:
            dated_dirs.append((
                entry,
                dt.date_from.pathstem(entry.name, get_date_part=get_date_str)
            ))
        except Exception:
            pass
    if not dated_dirs:
        raise FileNotFoundError(LogMsg(
            "No dated dirs found under parent", 
            parent=str(parent)
        ))
    dated_dirs.sort(key=lambda tup: tup[1], reverse=descending)
    return Array.map(dated_dirs, lambda tup: tup[0])


def get_timesorted_files(
    parent: StrPath,
    /,
    get_date_str: Callable[[str], str] | None=None,
    target_ext: TargetExt | None=None,
    descending: bool=True,
    filter_fn: Callable[[str], bool] | None=None
) -> list[Path]:
    target_ext = normalize_ext_input(target_ext) if target_ext else []
    target_files = get_directory_files(
        parent, 
        target_ext, 
        recursive=False, 
        filter_fn=filter_fn
    )
    get_date_str = (
        (lambda s: s.split("_", 1)[0]) if get_date_str is None 
        else get_date_str
    )
    dated_files: list[tuple[Path, dt.date]] = []
    for f in target_files:
        try:
            _d = dt.date_from.pathstem(f.stem, get_date_part=get_date_str)
            dated_files.append((f, _d))
        except Exception:
            pass
    if not dated_files:
        raise FileNotFoundError(LogMsg(
            f"No dated files found under {parent=}",
            filter_fn=annotate(filter_fn),
            target_ext=str(target_ext),
            target_files=str(target_files),
            dated_files=str(dated_files)
        ))

    dated_files.sort(
        key=lambda tup: tup[1],
        reverse=descending
    )
    return Array.map(dated_files, lambda tup: tup[0])


def get_most_recent_file(
    parent: StrPath,
    get_date_str: Callable[[str], str] | None=None,
    target_ext: TargetExt | None=None,
    filter_fn: Callable[[str], bool] | None=None
) -> Path:
    """ 
    uses date in filename, not file's stat 
    """
    target_files = get_timesorted_files(
        parent, 
        get_date_str, 
        target_ext, 
        True, 
        filter_fn
    )
    if not target_files:
        raise FileNotFoundError(LogMsg(
            f"No target files found under {parent=}",
            used_filter=bool(filter_fn),
            target_ext=str(target_ext)
        ))
    return target_files[0]


def remove_from_dir(
    dir: StrPath,
    /,
    target_ext: TargetExt | None=None,
    recursive: bool=False, 
    filter_fn: Callable[[str], bool] | None=None
) -> list[Path]:
    removed: list[Path] = []
    try:
        target_files = get_directory_files(
            dir, 
            target_ext, 
            recursive, 
            filter_fn
        )
        for f in target_files:
            f.unlink()
            removed.append(f)
        return removed
    except Exception as e:
        raise RuntimeError(LogMsg.err(
            error=e,
            dir=dir,
            target_ext=target_ext,
        )) from e



__all__ = export(
    get_directory_files, 
    find_file, 
    find_dir, 
    get_child_directories, 
    get_timesorted_directories, 
    get_timesorted_files, 
    get_most_recent_file,
    remove_from_dir,
    get_most_recent_dir
)