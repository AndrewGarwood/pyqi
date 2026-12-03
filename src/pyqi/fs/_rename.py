"""
*`@file`* `fs/_rename.py`
"""
from pathlib import Path
from ._path import (to_path)
from .types import (StrPath, TargetExt, RenameOperation)
from ._search import (get_directory_files)
from lute import LogMsg
from typing import (Optional, Callable, Sequence, Mapping)
from .. import (_array as Array)
from pyqi.utils.module import export
from pyqi.types import Arbitrary, resolve_arbitrary


def rename_dir_files(
    dir: StrPath,
    /,
    target_ext: TargetExt | None,
    how: RenameOperation,
    modifier: str,
    sep: str="_",
    recursive: bool=False, 
    filter_fn: Optional[Callable[[str], bool]]=None
) -> list[Path]: 
    sep = sep or ""
    target_files = get_directory_files(
        dir, 
        target_ext, 
        recursive, 
        filter_fn
    )
    return (
        rename_files(target_files, how=how, modifiers=modifier, sep=sep) 
        if target_files 
        else []
    )

def rename_files(
    files: StrPath | Sequence[StrPath] | Mapping[str, StrPath],
    /,
    how: RenameOperation,
    modifiers: Arbitrary[str] | None=None,
    sep: str="_",
) -> list[Path]:
    sep = sep or ""
    if not isinstance(how, RenameOperation):
        raise TypeError(LogMsg(
            f"invalid param 'how: RenameOperation'",
            how=how,
            sep=sep,
            files=files,
            modifiers=modifiers
        ))
    single_modifier: str | None = (
        modifiers if isinstance(modifiers, str)
        else "" if modifiers is None
        else None
    )
    resolved_modifiers = (
        resolve_arbitrary(modifiers) if single_modifier is None
        else tuple()
    )
    result: list[Path] = []
    if isinstance(files, (str, Path)): 
        path = to_path(files)
        modifier = (
            single_modifier if single_modifier is not None
            else resolved_modifiers[0] if resolved_modifiers
            else ""
        )
        new_path = _modify_filename(path, modifier or "", how, sep)
        if path != new_path: path.rename(new_path)
        result.append(new_path)
    elif isinstance(files, Sequence):
        paths = Array.map(files, to_path)
        if single_modifier is None:
            if len(resolved_modifiers) != len(paths):
                raise ValueError(LogMsg(
                    "Length of 'modifiers' must match length of 'files'",
                    num_files=len(paths),
                    num_modifiers=len(resolved_modifiers),
                ))
            for p, mod in zip(paths, resolved_modifiers):
                new_path = _modify_filename(p, mod or "", how, sep)
                result.append(new_path)
                if p != new_path: p.rename(new_path)
        else:
            seen: set[Path] = set()
            dupes: list[Path] = []
            for p in paths:
                if p in seen: dupes.append(p)
                else: seen.add(p)
            if dupes:
                raise ValueError(LogMsg(
                    "Duplicate paths in 'files' when using a single modifier",
                    dupes_preview=dupes[:5],
                    modifier=single_modifier
                ))
            for p in paths:
                new_path = _modify_filename(p, single_modifier, how, sep)
                result.append(new_path)
                if p != new_path: p.rename(new_path)
    elif isinstance(files, Mapping):
        for mod, raw_path in files.items():
            p = to_path(raw_path)
            new_path = _modify_filename(p, mod, how, sep)
            result.append(new_path)
            if p != new_path: p.rename(new_path)
    else:
        raise TypeError(LogMsg(
            f"Invalid param 'files'",
            expected='StrPath | Sequence[StrPath] | Mapping[str, StrPath]',
            received=f"{type(files)=}"
        ))
    return result

def _modify_filename(
    path: Path,
    modifier: str,
    how: RenameOperation,
    sep: str
) -> Path: 
    suffix = "".join(path.suffixes)
    base = path.name[:-len(suffix)] if suffix else path.name
    new_name: str
    match how:
        case RenameOperation.PREPEND:
            if sep and base.startswith(sep): sep = ""
            new_name = (
                f"{modifier}{sep}{base}{suffix}" if not base.startswith(modifier) 
                else f"{base}{suffix}"
            )
        case RenameOperation.APPEND:
            if sep and base.endswith(sep): sep = ""
            new_name = (
                f"{base}{sep}{modifier}{suffix}" if not base.endswith(modifier)
                else f"{base}{suffix}"
            )
        case RenameOperation.REPLACE:
            new_name = f"{modifier}{suffix}"
        case _: # should be unreachable
            raise ValueError(LogMsg(f"Invalid param 'how: RenameOperation'"))
    return path.with_name(new_name)


__all__ = export(rename_dir_files, rename_files, _modify_filename)