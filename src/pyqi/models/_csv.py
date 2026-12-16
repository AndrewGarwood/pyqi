"""
*`@file`* `io/_csv`
"""
from __future__ import annotations as _annotations
import csv
from pathlib import Path
from ._enum import BaseStrEnum
from pyqi.utils.module import export


class Delimiter(BaseStrEnum):
    """
    enum for common delimiter characters
    ```
    TAB = "\\t"
    NEW_LINE = "\\n"
    COMMA = ","
    PIPE = "|"
    SEMICOLON = ";"
    COLON = ":"
    ```
    """
    TAB = "\t"
    NEW_LINE = "\n"
    COMMA = ","
    PIPE = "|"
    SEMICOLON = ";"
    COLON = ":"

        

def get_header_length(
    path: str | Path, 
    /, 
    encoding: str = "utf-8", 
    delimiter: str | Delimiter | None = None,
) -> int:
    """ 
    Parse the first record of a delimited text file and return its column count
    (or `0` if the file/header is empty).
    - When `delimiter is None`, uses `","` for `.csv` files and `"\\t"` otherwise.
    - Uses `csv.reader` for single-character delimiters so quoted delimiters are
      handled properly; falls back to `str.split` for multi-character delimiters.
    """
    p = Path(path)
    resolved_delim = (
        str(delimiter) if delimiter is not None
        else Delimiter.COMMA.value if p.suffix.casefold() == ".csv"
        else Delimiter.TAB.value
    )
    if len(resolved_delim) == 1:
        with p.open("r", encoding=encoding, newline="") as f:
            header = next(csv.reader(f, delimiter=resolved_delim), None)
            return len(header) if header else 0
    with p.open("r", encoding=encoding) as f:
        header_line = f.readline().rstrip("\r\n")
        if not header_line:
            return 0
        return len(header_line.split(resolved_delim))

__all__ = export(Delimiter, get_header_length)