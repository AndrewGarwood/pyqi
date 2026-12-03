"""
*`@file`* `fs/_archive`
"""
import bz2, gzip, lzma, shutil
from pathlib import Path
from typing import Any, Callable
from ._path import (StrPath, to_path, lname)
from ._dir import (ensure_exists)
from ._stat import format_bytestr, size_of
from pyqi.utils.module import export
from .types import ArchiveFormat
from lute import LogMsg, get_logger

mlog = get_logger(__file__, name_depth=1)

_SHUTIL_FORMATS: dict[ArchiveFormat, str] = {
    ArchiveFormat.ZIP: "zip",
    ArchiveFormat.TAR: "tar",
    ArchiveFormat.TAR_GZ: "gztar",
    ArchiveFormat.TGZ: "gztar",
    ArchiveFormat.TAR_BZ2: "bztar",
    ArchiveFormat.TAR_XZ: "xztar",
}

_SINGLE_FILE_OPENERS: dict[ArchiveFormat, Callable[..., Any]] = {
    ArchiveFormat.GZ: gzip.open,
    ArchiveFormat.BZ2: bz2.open,
    ArchiveFormat.XZ: lzma.open,
}

def _detect_archive_format(path: Path) -> ArchiveFormat | None:
    lower_name = path.name.lower()
    for fmt in sorted(ArchiveFormat, key=len, reverse=True):
        if lower_name.endswith(fmt):
            return fmt
    return None

def archive_stem(path: StrPath) -> Path:
    """ 
    *`@returns`* `path` without archive suffix (`assuming path.name.lower()` is some `ArchiveFormat` value)
    """
    path = to_path(path)
    fmt = _detect_archive_format(path)
    if fmt is not None:
        return path.with_name(path.name[:-len(fmt)])
    return path


def extract_archive(
    src: StrPath,
    dst: StrPath | None=None,
    /,
    *,
    overwrite: bool=False,
    verbose: bool=True
) -> Path:
    """
    if `dst is None`: derive dst from `archive_stem(src)`
        - `report.zip` -> `report/`
        - `data.csv.gz` -> `data.csv`
    """
    try:
        src = to_path(src)
        if not src.exists():
            raise FileNotFoundError(f"src path does not exist")
        fmt = _detect_archive_format(src)
        if fmt and fmt in _SINGLE_FILE_OPENERS:
            if dst is None:
                out_path = archive_stem(src)
            else:
                dst_path = to_path(dst)
                out_path = (
                    dst_path.joinpath(archive_stem(src).name) 
                    if dst_path.is_dir() 
                    else dst_path
                )
            if out_path.exists() and not overwrite:
                raise FileExistsError(f"dst path exists & {overwrite=}")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with _SINGLE_FILE_OPENERS[fmt](src, "rb") as fin, out_path.open("wb") as fout:
                shutil.copyfileobj(fin, fout)
            dst = out_path
        else:
            dst = archive_stem(src) if dst is None else to_path(dst)
            if dst.exists() and not overwrite:
                raise FileExistsError(f"dst path exists & {overwrite=}")
            ensure_exists(dst)
            unpack_fmt = _SHUTIL_FORMATS.get(fmt) if fmt is not None else None
            shutil.unpack_archive(filename=str(src), extract_dir=str(dst), format=unpack_fmt)
        if verbose:
            archive_size_bytes = src.stat().st_size
            extracted_size_bytes = size_of(dst)
            compression_ratio = (extracted_size_bytes / archive_size_bytes
                if archive_size_bytes > 0
                else float("nan")
            )
            mlog.info(LogMsg(
                f"Finished:",
                f"Extracted {lname(src)} → {lname(dst)}",
                src_size_bytes=f"{archive_size_bytes} ({format_bytestr(archive_size_bytes)})",
                dst_size_bytes=f"{extracted_size_bytes} ({format_bytestr(extracted_size_bytes)})",
                compression_ratio=f"{compression_ratio:.2f}"
            ))
        return dst
    except Exception as e:
        raise RuntimeError(LogMsg.err(e,
            src=str(src),
            dst=str(dst)
        )) from e

__all__ = export(archive_stem, extract_archive)