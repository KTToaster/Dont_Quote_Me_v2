## IMPORTS ##
import re
from typing import Any, Iterable

## CONSTANTS ##
QUOTE_TIMEOUT = 3600  # The number of seconds to wait before removing the cached quotes of a client.
QUOTE_PATTERN = re.compile(r'["\'“”‘’]+(.+)["\'“”‘’]+|(.+)\s*-')
QUOTED_PATTERN = re.compile(r'["\'“”‘’].*?["\'“”‘’]\s*-\s*(.+)$|.*?\s*-\s*(.+)$')

## STATIC METHODS ##
def stringify_array(arr:Iterable[Any], delim:str=", ") -> str:
  """Creates a string showing all the values of an array.
  Params:
    arr (list): The array to stringify.
    delim (str): The delimiter to separate the strings by.
  Returns:
    str: The stringified array.
  """
  response = ""
  for val in arr[:-1]:
    response += str(val)
    response += delim
  response += arr[-1]
  return response
# End of stringify_array()