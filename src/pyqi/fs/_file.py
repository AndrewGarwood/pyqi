"""
*`@file`* `fs/_file.py`
"""
import time, shutil, tempfile
from datetime import datetime
from pathlib import Path
from lute import get_logger
from ._path import (StrPath, to_path, is_file)
from lute import LogMsg
from .. import _array as Array
from pyqi.utils.module import export


mlog = get_logger(__file__)

def wait_for_file_unlock(
    path: StrPath,
    /,
    timeout_seconds: float = 60.0,
    poll_seconds: float = 0.25,
) -> None:
    path = to_path(path)
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with path.open("rb+"): return
        except Exception as e:
            last_error = e
            time.sleep(poll_seconds)
    raise TimeoutError(LogMsg(
        f"File did not become unlocked",
        last_error_str=str(last_error),
        path=str(path)
    )) from last_error


def wait_for_file_exists(
    path: StrPath,
    /,
    timeout: float = 60.0,
    poll: float = 0.25,
    stable_checks: int = 3,
    *,
    allow_empty: bool = False,
) -> Path:
    """
    i.e. `is_stable_after_wait`
    Wait until file exists and size stabilizes for a few polls.
    """
    p = to_path(path)
    deadline = time.monotonic() + timeout
    stable = 0
    last_size = -1
    while time.monotonic() < deadline:
        if p.exists():
            size = p.stat().st_size
            size_ok = size >= 0 if allow_empty else size > 0
            if size_ok and size == last_size:
                stable += 1
                if stable >= stable_checks:
                    return p
            else:
                stable = 0
                last_size = size
        time.sleep(poll)
    raise TimeoutError(f"Timed out waiting for file: {p}")


def make_temp_file(src: StrPath, dst: StrPath, stem_suffix: str=".tmp") -> Path:
    tmppath: Path | None = None
    try:
        src = to_path(src)
        if not is_file(src):
            raise FileNotFoundError(f"{src.name} does not exist at given path")
        dst = to_path(dst)
        dst.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            dir=dst,
            prefix=f"{src.stem}{stem_suffix}",
            suffix=src.suffix,
            delete=False,
        ) as tmpfile:
            tmppath = Path(tmpfile.name)
        shutil.copy2(src, tmppath)
        return tmppath
    except Exception as e:
        if tmppath is not None:
            tmppath.unlink(missing_ok=True)
        raise RuntimeError(LogMsg.err(e,
            original=str(src),
            outdir=str(dst),
        )) from e


def copy_file(
    src: StrPath, 
    dst: StrPath | None=None,
    /,
    overwrite: bool=False
) -> Path:
    """
    wrapper for `shutil.copy2()`
    - *`@param`* `dst` can be `filepath` or `dirpath`, resolves to `filepath`
        - assumes `dst` directory already exists
    - *`@returns`* `dst (Path)` resolved `dst` filepath
    """
    try:
        src = to_path(src)
        if not is_file(src):
            raise FileNotFoundError(f"{src.name} does not exist at given path")
        if dst is None:
            dst = src.with_stem(f"{src.stem}_{datetime.now().strftime('%Y%m%dT%H%M%S')}")
        else:
            dst = to_path(dst)
            dst = dst.joinpath(src.name) if dst.is_dir() else dst
        
        if is_file(dst):
            if (not overwrite):
                raise FileExistsError(f"{dst.name=} already exists in dir {dst.parent=}")
            dst.unlink()
        shutil.copy2(src=src, dst=dst)
        return dst
    except Exception as e:
        raise RuntimeError(LogMsg.err(
            e, 
            original=src, 
            outpath=dst, 
            overwrite=overwrite
        )) from e


def stage_file(
    src: StrPath, 
    /, 
    dst: StrPath,
    overwrite: bool=False
) -> Path:
    """
    *`@param`* `dst (StrPath)` - can be filepath or dirpath
    """
    try:
        src = to_path(src)
        wait_for_file_unlock(src)
        dst = to_path(dst)
        if dst.is_dir():
            dst = dst.joinpath(f"{src.stem}.staged{src.suffix}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        copy_file(src, dst, overwrite=overwrite)
        wait_for_file_unlock(dst)
        return dst
    except Exception as e:
        raise RuntimeError(LogMsg.err(e, 
            src=str(src), 
            dst=str(dst), 
            overwrite=overwrite
        )) from e


def publish_staged_file(
    src: StrPath, 
    /, 
    *dst: StrPath,
    backup_existing: bool=True,
    backup_dir: StrPath | None=None,
    timestamp_fmt: str = '%Y%m%dT%H%M%S'
) -> list[Path]:
    published: list[Path] = []
    try:
        src = to_path(src)
        wait_for_file_unlock(src)
        for p in Array.map(dst, to_path):
            _dstfile: Path = p.joinpath(src.name) if p.is_dir() else p
            if _dstfile.is_file():
                wait_for_file_unlock(_dstfile)
                if backup_existing:
                    new_parent = to_path(backup_dir) if backup_dir else _dstfile.parent
                    new_parent.mkdir(parents=True, exist_ok=True)
                    backup_path = new_parent.joinpath(
                        f"{_dstfile.stem}.backup.{datetime.now().strftime(timestamp_fmt)}{_dstfile.suffix}"
                    )
                    shutil.move(str(_dstfile), str(backup_path))
                else:
                    _dstfile.unlink(missing_ok=True)
            _dstfile.parent.mkdir(parents=True, exist_ok=True)
            published.append(copy_file(src, _dstfile))
        return published
    except Exception as e:
        raise RuntimeError(LogMsg.err(
            e,
            src=str(src),
            dst=str(dst),
            backup_dir=str(backup_dir)
        )) from e


__all__ = export(
    wait_for_file_exists, 
    wait_for_file_unlock, 
    make_temp_file, 
    copy_file, 
    stage_file, 
    publish_staged_file
)