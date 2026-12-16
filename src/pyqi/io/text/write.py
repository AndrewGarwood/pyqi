"""
*`@file`* `io/text/write`
"""
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar, TypeAlias
from lute import LogMsg, annotate

T = TypeVar('T')

StrPath: TypeAlias = str | Path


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
    write list to file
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
        raise RuntimeError(LogMsg.err(e,
            f"Failed to write data to output path",
            path=str(path),
            data=annotate(data),
            sep_char=sep,
            normalize_fn=annotate(normalize)
        )) from e