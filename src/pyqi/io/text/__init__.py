"""
*`@module`* `io/text/__init__`
"""

from .read import (
    read_first_line, 
    read_list, 
    delimited_file as read_delimited_file
)
from .write import (write_list)