"""
*`@file`* `_json/write`
"""
import json
from pathlib import (Path)
from typing import TypeAlias, Any
from lute import (LogMsg, annotate)


StrPath: TypeAlias = str | Path

def file(
    data: Any, 
    path: StrPath, 
    /,
    indent: int=4, 
    **kwargs
) -> Path:
    try:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open('w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, **kwargs)
        return out_path
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            path=annotate(path),
            data=f'{type(data)}',
            kwargs=str(kwargs),
        )))
        raise

def dumpstr(data: Any, /, indent: int=4, **kwargs) -> str:
    try:
        return json.dumps(data, indent=indent, **kwargs)
    except Exception as e:
        e.add_note(str(LogMsg(
            "context:",
            data=f"{type(data)}",
            kwargs=str(kwargs),
        )))
        raise