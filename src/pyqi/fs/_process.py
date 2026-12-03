"""
*`@file`* `fs/_process.py`
"""

from pathlib import Path
import psutil, subprocess
from typing import Literal, overload
from pyqi.utils.module import export
from lute import (get_logger, LogMsg)
from ._path import to_path, normalized
from .types import (StrPath)

mlog = get_logger(Path(__file__).parent.stem)

def kill_procs(procs: list[psutil.Process], /, timeout: float=5.0) -> list[psutil.Process]:
    killed: list[psutil.Process] = []
    for p in procs:
        try:
            if p.is_running():
                p.kill()
                p.wait(timeout=timeout)
                killed.append(p)
        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess,
            psutil.TimeoutExpired,
            OSError,
        ) as e:
            mlog.warning(LogMsg.err(error=e, pid=getattr(p, "pid", None)))
            continue
    return killed

def terminate_process_instances(exepath: StrPath, /) -> int:
    """ terminates then kills """
    exepath = to_path(exepath)
    terminated: list[psutil.Process] = []
    for p in psutil.process_iter(["pid", "exe"]):
        try:
            exe = p.info["exe"]
            if not exe:
                continue
            if to_path(exe) == exepath:
                p.terminate()
                terminated.append(p)
            
        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess,
            OSError,
            Exception,
        ) as e:
            mlog.warning(LogMsg(
                f"Encountered error during psutil.process_iter",
                error=str(e),
                exepath=str(exepath)
            ))
            continue
    _, alive = psutil.wait_procs(terminated, timeout=10.0)
    if len(alive):
        mlog.info(LogMsg(f"Attempting Process.kill() for {len(alive)} proc(s) in alive"))
        kill_procs(alive)
    return len(terminated)

def launch_executable(exepath: StrPath, /, terminate_existing: bool=True) -> bool:
    """
    Launch an executable `(.exe)` if it is not already 
    running with `subprocess.Popen([str(exepath)])`
    
    Returns
    -------
    bool
        - `True` if a new process was launched.
        - `False` if the executable was already running and `terminate_existing = False`.
    """
    exepath = to_path(exepath)
    if exepath.suffix.lower() != '.exe':
        raise ValueError(f"Invalid argument 'exepath' - does not have .exe extension")
    count: int = 0
    if terminate_existing:
        count = terminate_process_instances(exepath)
        print(f" > closed {count} instance(s) of {exepath.name}")
    else:
        for proc in psutil.process_iter(["exe"]):
            try:
                proc_exe = proc.info["exe"]
                if not proc_exe:
                    continue
                if to_path(str(proc_exe)) == exepath:
                    return False
            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
                OSError,
                Exception,
            ) as e:
                print(LogMsg(
                    f"Encountered error during psutil.process_iter",
                    error=str(e),
                    exepath=str(exepath)
                ))
                continue
    subprocess.Popen([str(exepath)])
    return True

def start_process(exepath: StrPath, /, terminate_existing: bool=True) -> int:
    # TODO: launch then return pid
    raise NotImplementedError()
    # return launch_executable(exepath, terminate_existing)

@overload
def find_process_by_open_file(
    path: StrPath,
    /,
    exepath: StrPath | None = None,
    *,
    strict: Literal[False] = False,
    by_filename: bool = False,
) -> psutil.Process | None: ...

@overload
def find_process_by_open_file(
    path: StrPath,
    /,
    exepath: StrPath | None = None,
    *,
    strict: Literal[True],
    by_filename: bool = False,
) -> psutil.Process: ...

@overload
def find_process_by_open_file(
    path: StrPath,
    /,
    exepath: StrPath | None = None,
    *,
    strict: bool = False,
    by_filename: bool = False,
) -> psutil.Process | None: ...

def find_process_by_open_file(
    path: StrPath, 
    /,
    exepath: StrPath | None = None, 
    *,
    strict: bool=False,
    by_filename: bool=False
) -> psutil.Process | None:
    """
    - *`@param`* `path` the full filepath (or filename if `by_filename == True`)
    - *`@param`* `exepath` if provided, filter processes such 
    that `info['name'].casefold() == to_path(exepath).name.casefold()`
    - *`@param`* `by_filename` - whether a file is matched using its full path or just its name
    - TODO: could instead introduce callable param. then could do things like `Function.Partial(String.contains, ...)`
    to call on `proc.open_files()[i].path`
    """
    target = (
        normalized(path).casefold() 
        if not by_filename 
        else to_path(path).name.casefold()
    )
    exename = to_path(exepath).name.casefold() if exepath else None
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            if exename:
                name = proc.info['name']
                if str(name).casefold() != exename:
                    continue
            for f in proc.open_files():
                compare_value = (
                    normalized(f.path).casefold() if not by_filename 
                    else Path(f.path).name.casefold()
                )
                if compare_value == target:
                    return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        except Exception as e:
            mlog.warning(LogMsg.err(e, f"Error checking process"))
    
    if strict:
        raise RuntimeError(LogMsg(
            f"Failed to find process holding target file",
            path=str(path),
            exepath=str(exepath),
            strict=strict
        ))
    return None


def kill_process_by_open_file(
    path: StrPath, 
    /,
    exepath: StrPath | None = None, 
    *,
    by_filename: bool=False,
    timeout: float=5.0,
    verbose: bool = True
) -> bool:
    proc = find_process_by_open_file(
        path, 
        exepath, 
        by_filename=by_filename
    )
    if (proc is None):
        if (verbose): 
            mlog.debug(LogMsg(
                f"Did not find process holding target file",
                path=str(path),
                exepath=str(exepath),
                by_filename=by_filename
            ))
        return False
    _killed = kill_procs([proc], timeout=timeout)
    if (verbose):
        mlog.debug(LogMsg(
            f"Length of processes killed = {len(_killed)}",
                path=str(path),
                exepath=str(exepath),
                by_filename=by_filename
        ))
    return bool(len(_killed))


__all__ = export(
    find_process_by_open_file, 
    kill_procs, 
    terminate_process_instances, 
    launch_executable,
    kill_process_by_open_file
)