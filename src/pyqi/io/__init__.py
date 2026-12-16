"""
*`@module`* `io`
"""

from . import text
from .text.read import (
    read_list, 
    read_first_line,
    delimited_file as read_delimited_file
)
from .text.write import (
    write_list,
)
