## IMPORTS ##
from dataclasses import dataclass
from discord import Message
from datetime import datetime as dt
import re


## CONSTANTS ##
QUOTE_TIMEOUT = 3600  # The number of seconds to wait before removing the cached quotes of a client.
QUOTE_PATTERN = re.compile(r'["\'“”‘’]+(.+)["\'“”‘’]+|(.+)\s*-')
QUOTED_PATTERN = re.compile(r'["\'“”‘’].*?["\'“”‘’]\s*-\s*(.+)$|.*?\s*-\s*(.+)$')

## CLASSES ##
@dataclass
class Quote():
  """A dataclass that holds all the data within of a quote
  """
  ## VALUES ##
  message_id:int  # The ID of the message that contained the quote.
  quote:str       # The actual quote that was said.
  quoted:str      # The alias of the person who was quoted.
  sent:float       # The UNIX timestamp of when the quote was sent.
  context:str=""  # The context attached to the quote.

  @staticmethod
  def fromMessage(message:Message) -> Quote | None:
    quote = re.search(QUOTE_PATTERN, message.content)
    quoted = re.search(QUOTED_PATTERN, message.content)

    if not quote or not quoted:
      return None
    quote = quote.string
    quoted = quoted.string
    context = message.content[message.content.rfind(quoted):].strip()
    
    return Quote(message.id, quote, quoted, message.created_at.timestamp(), context)
  # End of fromString()

  def toTuple(self) -> tuple[int, str, str, float, str]:
    return (
      self.message_id,
      self.quote,
      self.quoted,
      self.sent,
      self.context
    )
  # End of toTuple()
# End of Quote