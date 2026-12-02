"""
*`@module`* `fs`
"""

from .types import *
from ._path import *
# from ._dir import *
from ._file import *
from ._stat import *
from ._process import *
from ._rename import *
from ._search import *
from ._archive import (extract_archive, archive_stem)
from .tools import *

from . import (
    _dir as directory,
    _file as file,
    _path as path,
    _stat as stat,
    _process as process,
    _rename as rename_tool,
    _search as search,
    _archive as archive
)

from ._dir import (
    move as move_dir,
    ls as list_dir,
    is_writable as is_writable_dir,
    is_empty as is_empty_dir,
    ensure_exists as ensure_dir_exists,
    copy as copy_dir,
    empty as empty_dir
)