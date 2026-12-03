# pyqi documentation

`pyqi` is a local Python utility library providing shared primitives used across
internal automation and data-pipeline packages: typed models (`Result`,
registries, enum bases, `LockManager`, `Telemetry`, filter/sort/update specs),
filesystem/staging/process helpers, date/duration tools, JSON serialization,
collection/string/function helpers, and lightweight runtime validation.

Use `pyqi` when you want consistent enum-keyed registries, serializable config
models, file staging/locking/discovery, business-day date arithmetic, or
precondition guards shared with sibling packages (such as `resin`) without
re-implementing them per project.

## Installation (`uv` local editable sources)

`pyqi` requires Python >= 3.11 and depends on the local sibling package `lute`
(`../lute`) plus `psutil>=7.2.2`, `pydantic>=2.13.5`, and
`python-dateutil>=2.9.0.post0`.

When consuming `pyqi` from another local project with `uv`, declare `pyqi` in
`[project].dependencies` and configure `[tool.uv.sources]` for **both** `pyqi`
and its transitive local dependency `lute` (otherwise `uv` will attempt to
resolve `lute` from PyPI):

```toml
[project]
name = "my-app"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "pyqi",
]

[tool.uv.sources]
# Relative paths when `my-app` sits alongside `pyqi` and `lute`
# (e.g., C:\Users\<user>\dev\python_packages\my-app):
pyqi = { path = "../pyqi", editable = true }
lute = { path = "../lute", editable = true }
```

If your project lives outside the sibling directory, use a relative path to the
`python_packages` root or an absolute Windows path with forward slashes (or
escaped backslashes) in TOML:

```toml
[tool.uv.sources]
pyqi = { path = "C:/Users/<user>/dev/python_packages/pyqi", editable = true }
lute = { path = "C:/Users/<user>/dev/python_packages/lute", editable = true }
```

Then install/sync the environment from your project root:

```powershell
uv sync
```

## Guides

| Guide | Modules covered | Summary |
| --- | --- | --- |
| [models.md](models.md) | `pyqi.models` (`_result`, `_retry`, `_flow`, `_registry`, `_lock_manager`, `_telemetry`, `_sort`, `_update`, `_enum`, `_csv`, `_spreadsheet`, `_filter/*`) | `Result`, `RetryOptions`, `Flow`/`StageTransition`, registries, `LockManager`, `Telemetry`, enum base classes, CSV/spreadsheet metadata, filter/sort/update models |
| [filesystem-and-io.md](filesystem-and-io.md) | `pyqi.fs` (`_path`, `_dir`, `_file`, `_search`, `_stat`, `_rename`, `_archive`, `_process`, `tools`, `types`), `pyqi.io` (`text`) | Path normalization, dated filenames, dir/file operations, staging/locking, file/dir search, bulk renaming, archives, `psutil` process control, text list I/O |
| [datetime.md](datetime.md) | `pyqi._dt` (`_date`, `_datetime`, `_format`, `_minutes`, `_seconds`, `constants`, `tools`, `types`) | Date/datetime parsing & resolution, business days, weekday navigation, `compute_date`, Excel serial epochs, strftime codes, minute/second conversions |
| [json.md](json.md) | `pyqi._json` (`_serial`, `load`, `read`, `write`, `types`) | `Serial[T]` base class, `serialize()`, typed JSON file/string readers and writers, JSON type guards |
| [collections-strings-functions.md](collections-strings-functions.md) | `pyqi._array`, `pyqi._string`, `pyqi._function` | Eager array helpers (`map`, `filter`, `find`, `flat`, `reduce`, `MutReducer`, `matrix`), string conditions/predicates, `Deferred`, `Partial`, `PartialSecond` |
| [validation-and-utils.md](validation-and-utils.md) | `pyqi.validation` (`guard/*`, `require/*`), `pyqi.utils` (`module`, `safe`), `pyqi.types` | Type guards, precondition validators, `__all__` export helpers, non-throwing reflection (`safe`), core types (`Primitive`, `Atomic`, `resolve_arbitrary`, `cached_classproperty`, `SupportsComparison`) |

These guides document the current source verbatim, including known quirks and
bugs, so callers and agents do not rely on unimplemented or broken behavior.

## Top-level import surface (`pyqi/__init__.py`)

Source: [`src/pyqi/__init__.py`](../src/pyqi/__init__.py).

### Namespaces exported on `pyqi`

- `pyqi.Array` -> `pyqi._array`
- `pyqi.String` -> `pyqi._string`
- `pyqi.Function` -> `pyqi._function`
- `pyqi.dt` -> `pyqi._dt`
- `pyqi.Json` -> `pyqi._json`
- `pyqi.fs` -> `pyqi.fs`
- `pyqi.io` -> `pyqi.io`
- `pyqi.Csv` -> `pyqi.models._csv`
- `pyqi.validate` -> `pyqi.validation` (star-imports both `guard` and `require`)
- `pyqi.guard` -> `pyqi.validation.guard`
- `pyqi.require` -> `pyqi.validation.require`
- `pyqi.safe` -> `pyqi.utils.safe`

### Symbols re-exported directly on `pyqi`

- **Models (`from .models import *`):** `Result`, `RetryOptions`, `RetryOptionsDict`, `Flow`, `StageTransition`, `Registry`, `TypedRegistry`, `CallableRegistry`, `RegistryError`, `DuplicateRegistrationError`, `RegistryKeyError`, `RegistryCallError`, `LockManager`, `Telemetry`, `MetaEnum`, `BaseStrEnum`, `BaseIntEnum`, `SortOrder`, `SortOptions`, `SortOptionsDict`, `UpdateManifest`, `UpdateManifestDict`, `Delimiter`, `get_header_length`, `SpreadsheetMeta`, `SpreadsheetFileExt`, `NumberOperator`, `Operator`, `Filter`, `FilterDict`, `is_filter_dict`, `LogicalOperator`, `FilterGroup`, `FilterGroupDict`, `is_filter_group_dict`
- **Core types (`from .types import *`):** `Primitive`, `Atomic`, `is_primitive`, `is_atomic`, `Arbitrary`, `Resolved`, `resolve_arbitrary`, `FlexStr`, `FlexInt`, `cached_classproperty`, `SupportsComparison`
- **Utils (`from .utils import *`):** `export`, `export_symbols`, `HasDunderName`, `safe`
- **Direct convenience export:** `MutReducer` (from `pyqi._array._reduce`)

### Notable submodule-only imports (NOT exported on `pyqi` or parent `__init__`)

| Symbol(s) | Required import |
| --- | --- |
| `is_positive_number` | `from pyqi.validation.guard.number import is_positive_number` |
| `standardize_row_length` | `pyqi.Array.matrix.standardize_row_length` |

## Architecture Decision Records

See [adr/README.md](adr/README.md) for the ADR naming convention (`NNNN-short-title.md`) and status.

## Environment & runtime notes

- **Python version:** `>=3.11` (uses `enum.StrEnum`, `typing.Self`, `typing.NotRequired`, `BaseException.add_note`).
- **Dependencies:** `lute` (used heavily for `LogMsg`, `annotate`, `get_logger`), `psutil>=7.2.2` (used by `pyqi.fs._process`), `python-dateutil>=2.9.0.post0` (used by `pyqi._dt`). `pydantic>=2.13.5` is declared in [`pyproject.toml`](../pyproject.toml) but is not currently imported by any module in `src/pyqi/`.
- **Windows/OS-specific behavior:**
  - `pyqi.fs._process.launch_executable` strictly requires a `.exe` extension (Windows executables).
  - `pyqi.fs._file.wait_for_file_unlock` opens files in `"rb+"` mode, which reliably detects exclusive file locks on Windows (e.g., Excel) but not advisory locks on POSIX.
  - `pyqi._dt._format.FormatCode` includes POSIX compound directives (`%F`, `%D`, `%R`, `%T`, `%r`) that may not be supported uniformly by Windows `strftime`.
- **Entry point caveat:** [`pyproject.toml`](../pyproject.toml) defines `[project.scripts] pyqi = "pyqi:main"`, but `pyqi/__init__.py` does not define a `main` function, so invoking the `pyqi` CLI script currently fails with `AttributeError`.
- **Tests:** There is currently no `tests/` directory or automated test suite in this repository.