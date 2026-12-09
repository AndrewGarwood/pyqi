"""
*`@file`* `io/text`
"""
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar, TypeAlias
from lute import LogMsg, annotate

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


def write_list(
    data: Iterable[T],
    path: StrPath,
    /,
    sep: str = "\n",
    ext: str | None = None,
    encoding: str = "utf-8",
    overwrite: bool = True,
    normalize: Callable[[T], str] = str,
) -> Path:
    """
    - Keeps `path`'s existing suffix when `ext is None` (defaults to `".txt"` if `path` has no suffix).
    - When `ext` is provided, rewrites the suffix (prepending `'.'` if omitted).
    - Creates parent directories if missing and writes using `encoding` (default `"utf-8"`).
    - Raises `RuntimeError` (chaining `FileExistsError`) when `overwrite=False` and target exists.
    """
    try:
        out_path = Path(path)
        if ext is not None:
            resolved_ext = ext if ext.startswith(".") else f".{ext}"
            out_path = out_path.with_suffix(resolved_ext)
        elif not out_path.suffix:
            out_path = out_path.with_suffix(".txt")
        if out_path.exists() and not overwrite:
            raise FileExistsError(f"{out_path} already exists & {overwrite=}")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding=encoding) as f:
            for item in data:
                f.write(f"{normalize(item)}{sep}")
        return out_path
    except Exception as e:
        raise RuntimeError(LogMsg.err(
            e,
            f"Failed to write data to output path",
            path=str(path),
            data=annotate(data),
            sep_char=sep,
            normalize_fn=annotate(normalize)
        )) from e