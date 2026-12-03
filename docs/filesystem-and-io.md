# Filesystem & I/O (`pyqi.fs`, `pyqi.io`)

`pyqi.fs` provides path normalization, dated naming, directory operations,
file staging/locking, recursive search, size/stat queries, bulk renaming,
archive extraction, and `psutil`-based process helpers. `pyqi.io` provides
line/delimited text list I/O.

## Import surface

```python
from pyqi import fs, io

# Submodule aliases exposed on `pyqi.fs`:
#   fs.directory    -> pyqi.fs._dir
#   fs.file         -> pyqi.fs._file
#   fs.path         -> pyqi.fs._path
#   fs.stat         -> pyqi.fs._stat
#   fs.process      -> pyqi.fs._process
#   fs.rename_tool  -> pyqi.fs._rename
#   fs.search       -> pyqi.fs._search
#   fs.archive      -> pyqi.fs._archive
#
# Directory helpers are NOT star-imported directly; instead `fs` exposes
# suffixed aliases:
#   fs.move_dir, fs.list_dir, fs.is_writable_dir, fs.is_empty_dir,
#   fs.ensure_dir_exists, fs.copy_dir, fs.empty_dir
#
# Submodule-only (not in __all__):
from pyqi.fs._process import start_process  # NotImplementedError stub
```

---

## Types & Enums (`fs/types.py`)

Source: [`src/pyqi/fs/types.py`](../src/pyqi/fs/types.py). Exported on `pyqi.fs`.

- `StrPath = str | Path`
- `DataExt = Literal[".json", ".parquet", ".tsv", ".txt", ".csv", ".xlsx"] | str`
- `TargetExt = DataExt | Sequence[DataExt]`
- `PathInput = StrPath | Sequence[StrPath]`
- `RenameOperation(BaseStrEnum)`: `PREPEND = "prepend"`, `APPEND = "append"`, `REPLACE = "replace"` (`auto()`).
- `ArchiveFormat(BaseStrEnum)`: `ZIP = ".zip"`, `TAR = ".tar"`, `TAR_GZ = ".tar.gz"`, `TGZ = ".tgz"`, `TAR_BZ2 = ".tar.bz2"`, `TAR_XZ = ".tar.xz"`, `GZ = ".gz"`, `BZ2 = ".bz2"`, `XZ = ".xz"`.
- `SizeUnit(BaseStrEnum)`: `BYTE = "B"`, `KILOBYTE = "KB"`, `MEGABYTE = "MB"`, `GIGABYTE = "GB"`, `TERRABYTE = "TB"` (**note spelling:** double `R` in `TERRABYTE`).

---

## Path Helpers (`fs/_path.py`)

Source: [`src/pyqi/fs/_path.py`](../src/pyqi/fs/_path.py). Exported on `pyqi.fs` and `pyqi.fs.path`.

| Function | Signature | Behavior / Notes |
| --- | --- | --- |
| `to_path` | `(path: StrPath \| PurePath, /, expanduser: bool \| Literal['auto'] = 'auto', resolve: bool = False) -> Path` | Converts to `Path`. Expands leading `~` when `expanduser` is truthy/`'auto'`. |
| `normalized` | `(path: StrPath, /) -> str` | `os.path.normcase(os.path.abspath(os.fspath(str(path))))`. |
| `normalize_ext_input` | `(ext: TargetExt) -> list[str \| DataExt]` | Wraps non-empty `str` as `[ext]`, converts non-`None` sequence to `list`, else `[]`. |
| `has_target_ext` | `(s: StrPath, target_ext: TargetExt) -> bool` | Case-insensitive comparison of `to_path(s).suffix` against `target_ext`. |
| `is_file` | `(path: StrPath, /, absolute: bool = False) -> bool` | `p.is_file()` and optionally `p.is_absolute()`. |
| `is_dir` | `(path: StrPath, /, absolute: bool = False) -> bool` | `str(p) != "."` and `p.is_dir()` and optionally `p.is_absolute()`. **Caveat:** returns `False` for `"."` and `""`. |
| `home` | `() -> Path` | `Path.home()`. |
| `lname` | `(path: StrPath, /, prefix: str \| None = '~', depth: int = 2, sep: str = '/') -> str` | Shortened display path using the last `max(abs(depth), 1)` parts, prefixed with `f"{prefix or ''}{sep}"`. |
| `sanitize_filename` | `(value: str) -> str` | Strips whitespace, replaces `[\\/:*?"<>|]+` with `_`, collapses non-leading `_+` to `_`. |
| `dated_folder` | `(base: StrPath = "", ref: date \| None = None, suffix: str = "", fmt: str = FormatString.YMD_DOT) -> Path` | Builds `{base}/{ref.strftime(fmt)}[_suffix]`; `ref` defaults to `date.today()`. |
| `dated_filename` | `(base: str = "", ext: DataExt \| str \| None = None, ref: date \| datetime \| None = None, fmt: FormatString \| str = FormatString.YMD_DOT, how: RenameOperation \| Literal['auto'] = RenameOperation.PREPEND) -> str` | Sanitizes `base`, ensures leading `.` on `ext` (or derives from `Path(base).suffix`, raising `ValueError` if missing). `how='auto'` formats `filename` via `strftime` if `can_format(filename)` else prepends `{datestamp}_`. `RenameOperation.APPEND` strips only the resolved `ext` suffix, preserving multi-dot stems (e.g., `a.b.csv` -> `a.b_{stamp}.csv`). |
| `is_nonlocal` | `(path: StrPath, /, *condition: Callable[[str], bool]) -> bool` | `True` if `str(path)` contains `"http://"` or `"https://"` (case-insensitive) or any supplied predicate returns `True`. |

```python
from datetime import date
from pyqi import fs

name = fs.dated_filename("sales:report", ext="csv", ref=date(2026, 3, 15))
# "2026.03.15_sales_report.csv"
```

---

## Directory Operations (`fs/_dir.py`)

Source: [`src/pyqi/fs/_dir.py`](../src/pyqi/fs/_dir.py).
Access via `fs.directory.<name>` or the aliased functions on `pyqi.fs`.

| `fs` alias | `fs.directory` signature | Behavior / Caveats |
| --- | --- | --- |
| `ensure_dir_exists` | `ensure_exists(path: StrPath, /, parents=True, exist_ok=True) -> bool` | Creates dir if `not is_dir(path)`. Returns `True` if created, `False` if already existed. |
| `is_writable_dir` | `is_writable(path: StrPath, /, mkdir: bool = True) -> bool` | **Side effect:** creates directory (when `mkdir=True`) and writes/unlinks a `.write_test.tmp` probe file. Catches errors, logs warning, returns `False`. |
| `empty_dir` | `empty(dir: StrPath, /) -> bool` | Recursively deletes all children (`shutil.rmtree` / `unlink`), returns `True` if empty (`False` if not a dir). |
| `list_dir` | `ls(dir: StrPath, /) -> list[str]` | `os.listdir(dir)`; raises `ValueError` if not a directory. |
| `is_empty_dir` | `is_empty(dir: StrPath) -> bool` | `not ls(dir)`; raises `ValueError` if not a directory. |
| `copy_dir` | `copy(src: StrPath, dst_parent: StrPath \| None = None, /, name: str \| None = None, copy_suffix: str = " - Copy({i})") -> Path` | Copies tree with `shutil.copytree`. On name collision, increments `i` starting at `1` and formats `copy_suffix.format(i, i=i)` (supporting both named `{i}` and positional `{}` placeholders). |
| `move_dir` | `move(src: StrPath, dst: Path, /) -> Path` | Moves directory with `shutil.move`. Raises `ValueError` if `src` is not a dir; `FileExistsError` if `dst.exists()`. |

---

## File Operations & Staging (`fs/_file.py`)

Source: [`src/pyqi/fs/_file.py`](../src/pyqi/fs/_file.py). Exported on `pyqi.fs` and `pyqi.fs.file`.

```python
wait_for_file_unlock(path: StrPath, /, timeout_seconds: float = 60.0, poll_seconds: float = 0.25) -> None
wait_for_file_exists(
    path: StrPath,
    /,
    timeout: float = 60.0,
    poll: float = 0.25,
    stable_checks: int = 3,
    *,
    allow_empty: bool = False,
) -> Path
make_temp_file(src: StrPath, dst: StrPath, stem_suffix: str = ".tmp") -> Path
copy_file(src: StrPath, dst: StrPath | None = None, /, overwrite: bool = False) -> Path
stage_file(src: StrPath, /, dst: StrPath, overwrite: bool = False) -> Path
publish_staged_file(
    src: StrPath,
    /,
    *dst: StrPath,
    backup_existing: bool = True,
    backup_dir: StrPath | None = None,
    timestamp_fmt: str = "%Y%m%dT%H%M%S",
) -> list[Path]
```

### Behavior & caveats

- `wait_for_file_unlock`: polls `path.open("rb+")` until monotonic deadline, raising `TimeoutError` chained from last error. On Windows, reliably detects exclusive Excel/Office locks; on POSIX, file locks are advisory so `rb+` can succeed while another process holds the file.
- `wait_for_file_exists`: polls with `time.monotonic()` until `path.exists()` and `st_size` (`> 0` by default, or `>= 0` when `allow_empty=True`) remains identical for `stable_checks` consecutive polls, else raises `TimeoutError`.
- `make_temp_file`: creates a unique temp file in `dst` via `tempfile.NamedTemporaryFile(prefix=f"{src.stem}{stem_suffix}", suffix=src.suffix, delete=False)`, copies `src` into it via `shutil.copy2`, and returns its `Path` (cleaning up the temp file on error and wrapping failures in `RuntimeError`).
- `copy_file`: wraps `shutil.copy2` (errors wrapped in `RuntimeError`). Accepts file or directory `dst`. When `dst is None`, creates a timestamped sibling using Windows-safe `%Y%m%dT%H%M%S` (`{stem}_{timestamp}{suffix}`).
- `stage_file`: waits for `src` unlock, copies to `dst` (if `dst` is an existing dir, writes `{src.stem}.staged{src.suffix}`), waits for `dst` unlock. Wraps errors in `RuntimeError`.
- `publish_staged_file`: copies `src` to one or more file or directory destinations (resolving directory targets to `p / src.name`), waiting for unlock and optionally backing up existing target files to `{stem}.backup.{timestamp}{suffix}` (creating `backup_dir` if needed and moving with `shutil.move`) before copying. Wraps errors in `RuntimeError`.

---

## Search & Time-Sorted Discovery (`fs/_search.py`)

Source: [`src/pyqi/fs/_search.py`](../src/pyqi/fs/_search.py). Exported on `pyqi.fs` and `pyqi.fs.search`.

```python
get_directory_files(
    dir: StrPath,
    target_ext: TargetExt | None = None,
    recursive: bool = False,
    filter_fn: Callable[[str], bool] | None = None,
    *,
    match_on: Literal["name", "stem"] = "name",
) -> list[Path]

find_file(
    parent: StrPath,
    /,
    target_ext: TargetExt | None = None,
    recursive: bool = False,
    filter_fn: Callable[[str], bool] | None = None,
    *,
    require_unique: bool = True,
    _raise_on_missing: bool = True,
) -> Path | None  # Path when _raise_on_missing=True

find_dir(
    parent: StrPath,
    recursive: bool = False,
    filter_fn: Callable[[str], bool] | None = None,
) -> list[Path]

get_child_directories(parent: StrPath, /, filter_fn: Callable[[str], bool] | None = None) -> list[Path]

get_timesorted_directories(
    parent: StrPath,
    /,
    get_date_str: Callable[[str], str] = lambda x: x[:10],
    filter_fn: Callable[[str], bool] | None = None,
    descending: bool = True,
) -> list[Path]

get_most_recent_dir(
    parent: StrPath,
    /,
    get_date_str: Callable[[str], str] = lambda x: x[:10],
    filter_fn: Callable[[str], bool] | None = None,
) -> Path

get_timesorted_files(
    parent: StrPath,
    /,
    get_date_str: Callable[[str], str] | None = None,  # defaults to s.split("_", 1)[0]
    target_ext: TargetExt | None = None,
    descending: bool = True,
    filter_fn: Callable[[str], bool] | None = None,
) -> list[Path]

get_most_recent_file(
    parent: StrPath,
    get_date_str: Callable[[str], str] | None = None,
    target_ext: TargetExt | None = None,
    filter_fn: Callable[[str], bool] | None = None,
) -> Path

remove_from_dir(
    dir: StrPath,
    /,
    target_ext: TargetExt | None = None,
    recursive: bool = False,
    filter_fn: Callable[[str], bool] | None = None,
) -> list[Path]
```

### Behavior & caveats

- `get_directory_files`: `filter_fn` receives `_path.name` by default (`match_on="name"`), or `_path.stem` when `match_on="stem"` is passed—so both positive and negative predicates (e.g., `String.not_contains`) work accurately. Non-recursive scans stop after the top directory without walking subdirectories.
- `find_file`: raises `FileNotFoundError` (with added context note) when missing and `_raise_on_missing=True`; raises `RuntimeError` when `require_unique=True` and >1 matches are found.
- `get_child_directories`: returns `[]` if `parent` does not exist or is not a directory. `get_timesorted_directories` and `get_most_recent_dir` raise `FileNotFoundError` when `parent` does not exist or has no parseable dated child directories.
- `get_timesorted_files` / `get_timesorted_directories`: sort by parsed filename/dirname dates (not filesystem `mtime`), silently skipping unparseable entries and raising `FileNotFoundError` if none parse.
- `remove_from_dir`: permanently unlinks matching files and returns deleted `Path`s (wraps failures in `RuntimeError`).

---

## Bulk Renaming (`fs/_rename.py`)

Source: [`src/pyqi/fs/_rename.py`](../src/pyqi/fs/_rename.py). Exported on `pyqi.fs` and `pyqi.fs.rename_tool`.

```python
rename_dir_files(
    dir: StrPath,
    /,
    target_ext: TargetExt | None,
    how: RenameOperation,
    modifier: str,
    sep: str = "_",
    recursive: bool = False,
    filter_fn: Callable[[str], bool] | None = None,
) -> list[Path]

rename_files(
    files: StrPath | Sequence[StrPath] | Mapping[str, StrPath],
    /,
    how: RenameOperation,
    modifiers: Arbitrary[str] | None = None,
    sep: str = "_",
) -> list[Path]

_modify_filename(path: Path, modifier: str, how: RenameOperation, sep: str) -> Path
```

### Behavior & caveats

- **Mapping direction:** When passing a `Mapping` to `rename_files`, keys are **modifier strings** and values are **`StrPath` paths** (`{modifier: path}`).
- When passing a `Sequence` of files and a single `str` modifier, that modifier is applied to every file (rejecting duplicate paths with `ValueError`). Passing a sequence of modifiers requires `len(modifiers) == len(files)` (`ValueError` otherwise).
- `_modify_filename` preserves multi-part suffixes (`"".join(path.suffixes)`) and handles extensionless files safely.
- `PREPEND` / `APPEND` are idempotent if `base` already starts/ends with `modifier`.

---

## Stats, Sizes & Deletion (`fs/_stat.py`, `fs/tools.py`)

Sources: [`src/pyqi/fs/_stat.py`](../src/pyqi/fs/_stat.py), [`src/pyqi/fs/tools.py`](../src/pyqi/fs/tools.py). Exported on `pyqi.fs`.

| Function | Signature | Behavior / Notes |
| --- | --- | --- |
| `format_bytestr` | `(num_bytes: int, /) -> str` | Formats using 1024-based `SizeUnit` (`B`..`TB`) to 2 decimal places (e.g., `"1.50 KB"`). |
| `size_of_file` | `(path: StrPath, /) -> int` | `to_path(path).stat().st_size`. |
| `size_of_dir` | `(dir: StrPath, /) -> int` | Recursive sum of file sizes via `rglob("*")`; wraps errors in `RuntimeError`. |
| `size_of` | `(path: StrPath, /) -> int` | Dispatches to `size_of_dir` or `size_of_file`; wraps errors in `RuntimeError`. |
| `get_stat` | `(path: StrPath, /) -> os.stat_result` | Raises `FileNotFoundError` if path does not exist. |
| `delete` | `(path: StrPath, /, *, missing_ok: bool = True) -> None` | Unlinks a file, or empties (`directory.empty`, including its 1s sleep) and `rmdir`s a directory. Raises `FileNotFoundError` if missing and `missing_ok=False`. |

---

## Archives (`fs/_archive.py`)

Source: [`src/pyqi/fs/_archive.py`](../src/pyqi/fs/_archive.py). Exported on `pyqi.fs` and `pyqi.fs.archive`.

```python
archive_stem(path: StrPath) -> Path
extract_archive(
    src: StrPath,
    dst: StrPath | None = None,
    /,
    *,
    overwrite: bool = False,
    verbose: bool = True,
) -> Path
```

- `archive_stem` strips the longest matching `ArchiveFormat` suffix (e.g., `.tar.gz` before `.gz`), returning `path` unchanged if none matches.
- `extract_archive` preserves `src`'s original casing while detecting `ArchiveFormat` case-insensitively:
  - Multi-file archives (`.zip`, `.tar`, `.tar.gz`, `.tgz`, `.tar.bz2`, `.tar.xz`): extracted via `shutil.unpack_archive` into `dst` (defaulting to directory `archive_stem(src)`).
  - Single-file compressed streams (`.gz`, `.bz2`, `.xz`): decompressed via `gzip`/`bz2`/`lzma` into `archive_stem(src)` when `dst is None`, into `dst / archive_stem(src).name` when `dst` is an existing directory, or directly to `dst` otherwise.
  - Logs archive/extracted sizes (`size_of`) and compression ratio when `verbose=True`, and wraps all errors in `RuntimeError`.

---

## Process Helpers (`fs/_process.py`)

Source: [`src/pyqi/fs/_process.py`](../src/pyqi/fs/_process.py). Exported on `pyqi.fs` and `pyqi.fs.process`. Requires `psutil`.

```python
kill_procs(procs: list[psutil.Process], /, timeout: float = 5.0) -> list[psutil.Process]
terminate_process_instances(exepath: StrPath, /) -> int
launch_executable(exepath: StrPath, /, terminate_existing: bool = True) -> bool
start_process(exepath: StrPath, /, terminate_existing: bool = True) -> int  # NotImplementedError (not in __all__)
find_process_by_open_file(
    path: StrPath,
    /,
    exepath: StrPath | None = None,
    *,
    strict: bool = False,
    by_filename: bool = False,
) -> psutil.Process | None  # psutil.Process when strict=True
kill_process_by_open_file(
    path: StrPath,
    /,
    exepath: StrPath | None = None,
    *,
    by_filename: bool = False,
    timeout: float = 5.0,
    verbose: bool = True,
) -> bool
```

### OS behavior & caveats

- **Windows-oriented:** `launch_executable` strictly requires `exepath.suffix.lower() == '.exe'` (raises `ValueError` otherwise) and spawns via `subprocess.Popen([str(exepath)])`. Returns `False` if already running and `terminate_existing=False`.
- `kill_procs`: calls `p.kill()` and `p.wait(timeout=timeout)` on each running process, logging `NoSuchProcess` / `AccessDenied` / `ZombieProcess` / `TimeoutExpired` / `OSError` via `mlog.warning` and continuing with remaining processes.
- `find_process_by_open_file`: iterates `psutil.process_iter(["pid", "name"])`, optionally filtering by executable filename (`to_path(exepath).name`, case-insensitive), and returns the **first** `psutil.Process` holding `path` open. Raises `RuntimeError` when `strict=True` and none is found.
- `kill_process_by_open_file`: finds one holder via `find_process_by_open_file` and kills it via `kill_procs`; returns `True` if killed, `False` if no holder was found or killing failed.

---

## Text List I/O (`pyqi.io`)

Sources: [`src/pyqi/io/__init__.py`](../src/pyqi/io/__init__.py), [`src/pyqi/io/text.py`](../src/pyqi/io/text.py).
Import: `from pyqi import io` (`io.read_list`, `io.write_list`) or `from pyqi.io import read_list, write_list`.

```python
read_list(
    path: StrPath,
    /,
    sep: str | None = None,                         # defaults to "\n"
    encoding: str = "utf-8",
    normalize: Callable[[str], T] = lambda x: x.strip(),
) -> list[T]

write_list(
    data: Iterable[T],
    path: StrPath,
    /,
    sep: str = "\n",
    ext: str | None = None,
    encoding: str = "utf-8",
    overwrite: bool = True,
    normalize: Callable[[T], str] = str,
) -> Path
```

### Behavior & caveats

- Both functions wrap all exceptions in `RuntimeError`.
- `read_list`: reads full file with `encoding` (default `"utf-8"`), `.strip()`s outer whitespace, splits on `sep`, skips blank/whitespace-only entries (and entries that normalize to `""`), and applies `normalize`.
- `write_list`: preserves `path`'s existing suffix when `ext is None` (defaulting to `".txt"` only if `path` has no suffix), rewrites the suffix when `ext` is explicitly given, creates missing parent directories, writes with `encoding` (default `"utf-8"`), and raises `RuntimeError` (chaining `FileExistsError`) if `overwrite=False` and the target already exists.

```python
from pyqi import io

out = io.write_list(["alpha", "beta"], "items.tmp", ext=".txt")  # writes items.txt
lines = io.read_list(out)  # ["alpha", "beta"]
```
