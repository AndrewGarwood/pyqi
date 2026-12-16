"""
*`@file`* `io/text/read`
"""
from pathlib import Path
from typing import Callable, Mapping, TypeVar, TypeAlias
from lute import LogMsg, annotate
from pyqi.models import Delimiter
import csv
T = TypeVar('T')

StrPath: TypeAlias = str | Path

def read_first_line(path: StrPath, /, encoding: str = "utf-8-sig") -> str:
    """
    reads the first *physical* line (e.g. the header row)
    - *`@returns`* `str` - an empty string if the file is empty.
    - *`@raises`* `FileNotFoundError` if the file doesn't exist.
    
    - Works with `.txt, .csv, and .tsv` files.
    - Reads only the first line, without loading the entire file into memory.
    - Removes trailing newline characters (`'\\r\\n'` or `'\\n'`) while preserving other whitespace.
    - default `encoding='utf-8-sig'` to handle an optional UTF-8 BOM (commonly found in CSV exports)
    """
    with Path(path).open("r", encoding=encoding) as f:
        return f.readline().rstrip("\r\n")


def read_list(
    path: StrPath, 
    /, 
    sep: str | None=None, 
    encoding: str = "utf-8",
    normalize: Callable[[str], T] = lambda x: x.strip(),
) -> list[T]:
    """
    read file content as list
    - *`@param`* `sep (str | None)` will default to `"\\n"`
    - *`@note`* blank/whitespace-only items (and items that normalize to `""`) are skipped
    """
    try:
        sep = sep or "\n"
        result: list[T] = []
        with Path(path).open('r', encoding=encoding) as f:
            data = f.read().strip()
            for item in data.split(sep):
                if not item.strip():
                    continue
                normalized = normalize(item)
                if isinstance(normalized, str) and not normalized:
                    continue
                result.append(normalized)
        return result
    except Exception as e:
        raise RuntimeError(LogMsg.err(e, 
            f"Failed to read list from file content",
            path=str(path),
            sep_char=sep,
            normalize_fn=annotate(normalize)
        )) from e

def delimited_file(
    path: StrPath, 
    /,
    delimiter: str | None = None,
    *,
    encoding: str = "utf-8-sig",
) -> list[list[str]]:
    path = Path(path)
    if delimiter is None:
        delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    with path.open("r", encoding=encoding, newline="") as f:
        reader = csv.reader(f, delimiter=delimiter)
        return list(reader)
