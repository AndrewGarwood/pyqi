"""
*`@file`* `fs/_path.py`
"""
import os, re
from datetime import date, datetime
from pathlib import Path, PurePath
from typing import Callable, Literal, Optional
from lute import LogMsg
from .types import (RenameOperation, StrPath, TargetExt, DataExt)
from .._dt._format import (FormatString, resolve_optional_date_code, can_format)
from .. import _string as String
from pyqi.utils.module import export


def normalize_ext_input(ext: TargetExt) -> list[str | DataExt]:
    return (
        [ext] if isinstance(ext, str) and bool(ext)
        else list(ext) if ext is not None 
        else []
    )

def has_target_ext(
    s: StrPath,
    target_ext: TargetExt
) -> bool:
    targets = normalize_ext_input(target_ext) 
    return bool(targets) and any(
        to_path(s).suffix.casefold() == ext.casefold() 
        for ext in targets
    ) 

def normalized(path: StrPath, /):
    """ *`@returns`* `os.path.normcase(os.path.abspath(os.fspath(str(path))))` """
    return os.path.normcase(os.path.abspath(os.fspath(str(path))))


def to_path(
    path: StrPath | PurePath, 
    /, 
    expanduser: bool | Literal['auto']='auto', 
    resolve: bool=False
) -> Path:
    """ 
    *`@returns`* `(Path(p) if not isinstance(p, Path) else p)`
    - `if ((expanduser or expanduser == 'auto') and p starts with '~')` 
        `return p.expanduser()`
    - `elif resolve: return p.resolve()`
    - `else p`
    """
    p = Path(path) if not isinstance(path, Path) else path
    should_expand = (
        (expanduser=='auto' or expanduser) and str(p).startswith('~')
    )
    return (
        p.expanduser() if should_expand
        else p.resolve() if resolve 
        else p
    )

def is_file(path: StrPath, /, absolute: bool=False) -> bool: # unnecessary/redundant since Path.exists() is sufficient
    """ *`@returns`* `p.is_file() and (not absolute or p.is_absolute())` """
    p = to_path(path or '')

    return (
        p.is_file() 
        and (not absolute or p.is_absolute()))

def is_dir(path: StrPath, /, absolute: bool=False) -> bool: # unnecessary/redundant since Path.exists() is sufficient
    """ 
    *`@returns`* `str(p) != "." and p.is_dir() and (not absolute or p.is_absolute())` 
    """
    p = to_path(path or '')
    return (
        str(p) != "." 
        and p.is_dir() 
        and (not absolute or p.is_absolute())
    )

def home() -> Path:
    """
    *`@returns`* `Path.home()`
    """
    return Path.home()

def lname(
    path: StrPath, 
    /, 
    prefix: Optional[Literal['~', '$', '...'] | str]='~',
    depth: int=2,
    sep: str = "/"
):
    """ 
    *`@returns`* `f"{prefix}{sep}{sep.join(p.parts[depth:])}"` 
    where `depth = -1 * max(abs(depth), 1)`
    """
    p = to_path(path)
    prefix = '' if prefix is None else prefix
    depth = -1 * max(abs(depth), 1)
    return f"{prefix}{sep}{sep.join(p.parts[depth:])}"


def sanitize_filename(value: str) -> str:
    value = value.strip()
    value = re.sub(r'[\\/:*?"<>|]+', "_", value)
    value = re.sub(r"(?<!^)_+", "_", value)
    return value


def dated_folder(
    base: StrPath="", 
    ref: date | None = None, 
    suffix: str="", 
    fmt: str=FormatString.YMD_DOT
) -> Path:
    """ *`@returns`* path to `'{base}/{datestamp(ref)}'` 
        - `'{base}/{datestamp(ref)}_{suffix}'` `if suffix is not None `
        - `'{datestamp(ref)}_{suffix}'` `if base is None`
    """
    if ref is None: ref = date.today()
    folder_name = ref.strftime(fmt)
    if suffix:
        folder_name += f"_{suffix}"
    return Path(base).joinpath(folder_name) if base else Path(folder_name)

def dated_filename(
    base: str="",
    ext: Optional[DataExt | str] = None,
    ref: date | datetime | None = None,
    fmt: FormatString | str=FormatString.YMD_DOT,
    how: RenameOperation | Literal['auto']= RenameOperation.PREPEND
) -> str:
    """ 
    - *`@param`* `ext` - if `None`, tries to derive `ext` from `base`
    - *`@returns`* `f"{datestamp(ref)}_{sanitize_filename(base)}{extension}"`
        - `f"{datestamp(ref)}{ext}"` if base is empty string
        - prepends `'.'` to extension if not present
    """
    ext = (
        Path(base).suffix if not ext
        else f".{ext}" if ext and not ext.startswith('.') 
        else ext
    )
    if (not ext):
        raise ValueError(LogMsg(
            f"Unable to resolve file extension (path.suffix) from arguments",
            base=base,
            ext=ext
        ))

    sanitized = sanitize_filename(base)
    filename = (
        f"{sanitized}{ext}" 
        if not sanitized.lower().endswith(ext.lower()) 
        else sanitized
    )
    if ref is None: ref = datetime.now()
    _datestamp = ref.strftime(fmt)
    result = f"{_datestamp}{ext}"
    if (filename != ext):
        match how:
            case RenameOperation.PREPEND:
                result = f"{_datestamp}_{filename}"
            case RenameOperation.APPEND:
                result = f"{filename.rsplit('.')[0]}_{_datestamp}{ext}"
            case RenameOperation.REPLACE:
                result = resolve_optional_date_code(ref, filename)
            case 'auto':
                result = (
                    resolve_optional_date_code(ref, filename) 
                    if can_format(filename)
                    else f"{_datestamp}_{filename}"
                )
            case _:
                raise ValueError(LogMsg.bad_arg(
                    how, "how", "Unsupported operation", RenameOperation, "Literal['auto']"
                ))
    return result
    return f"{_datestamp}_{filename}" if filename != ext else f"{_datestamp}{ext}"

def is_nonlocal(
    path: StrPath,
    /,
    *condition: Callable[[str], bool]
) -> bool:
    """ 
    
    *`@param`* `condition`
        - e.g. `condition = Function.Partial(String.contains, 'onedrive - ', ignore_case=True)`
    *`@returns`* `bool`
        - `String.contains(str(pathstr).casefold(), ("http://", "https://"))` or `any` conditions satisfied
        - `len(condition)=0` -> only check `if contains(...)`
    
    - motivation: decide whether to stage a file
    """
    pathstr = str(path)
    return (
        String.contains(str(pathstr).casefold(), ("http://", "https://"))
        or (
            any(c(str(pathstr)) for c in condition) if condition 
            else False
        )
    )



__all__ = export(
    normalize_ext_input, 
    has_target_ext, 
    normalized, 
    to_path, 
    is_file, 
    is_dir,
    home, 
    lname,
    sanitize_filename,
    dated_filename,
    dated_folder,
    is_nonlocal
)