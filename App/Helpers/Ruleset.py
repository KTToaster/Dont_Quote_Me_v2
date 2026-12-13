## IMPORTS ##
from dataclasses import dataclass
from enum import Enum
from datetime import datetime as dt

## ENUMS ##
class Gamemode(Enum):
  FIFTY_FIFTY=0
  FREE_FOR_ALL=1 # NOT IMPLEMENTED

## CLASSES ##
@dataclass
class Ruleset:
  name:str="Default"                      # The Name that identifies the ruleset
  quotes_channel:int|None=None            # The ID of the channel to scrape quotes from.
  round_limit:int=-1                      # The maximum number of rounds to play. When negative, there is no limit on the number of rounds to play. 
  gamemode:Gamemode=Gamemode.FIFTY_FIFTY  # The format of the game to play - only 50/50 is implemented.
  allow_aliases:bool=True                 # Whether or not to allow aliases while scraping.
  scrape_from:float=-1                    # The first point of time that quotes can be found. Stored as a unix timestamp in seconds. When negative, there is no limit to when the quotes can be scraped from.
  scrape_to:float=-1                      # The last point of time that quotes can be found. Stored as a unix timestamp in seconds. When negative, there is no limit to when the quotes can be scraped to.

  def toString(self) -> str:
    ruleset_string = f"{self.name}:\n"
    ruleset_string += f"Scraping From: \t<#{self.quotes_channel}>\n"
    ruleset_string += f"Round Limit: \t{"None" if self.round_limit < 1 else self.round_limit}\n"
    ruleset_string += f"Game Type: \t\t{self.gamemode.name.capitalize().replace("_", " ")}\n"
    ruleset_string += f"Using Aliases?: \t{self.allow_aliases}\n"
    ruleset_string += f"Scraping From: \t{"Forever" if self.scrape_from < 0 else dt.fromtimestamp(self.scrape_from).strftime("%Y-%m-%d %H:%M")}\n"
    ruleset_string += f"Scraping To: \t{"Forever" if self.scrape_to < 0 else dt.fromtimestamp(self.scrape_to).strftime("%Y-%m-%d %H:%M")}\n"
    return ruleset_string
  # End of printRuleset()