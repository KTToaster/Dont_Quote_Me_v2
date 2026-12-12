## IMPORTS ##
from dataclasses import dataclass
from enum import Enum
from datetime import datetime as dt

## ENUMS ##
class GameType(Enum):
  FIFTY_FIFTY=0
  FREE_FOR_ALL=1 # NOT IMPLEMENTED

## CLASSES ##
@dataclass
class Ruleset():
  name:str="Default"                      # The Name that identifies the ruleset
  quotesChannel:int|None=None             # The ID of the channel to scrape quotes from.
  roundLimit:int=-1                       # The maximum number of rounds to play. When negative, there is no limit on the number of rounds to play. 
  gameType:GameType=GameType.FIFTY_FIFTY  # The format of the game to play - only 50/50 is implemented.
  allowAliases:bool=True                  # Whether or not to allow aliases while scraping.
  scrapeFrom:float=-1                     # The first point of time that quotes can be found. Stored as a unix timestamp in seconds. When negative, there is no limit to when the quotes can be scraped from.
  scrapeTo:float=-1                       # The last point of time that quotes can be found. Stored as a unix timestamp in seconds. When negative, there is no limit to when the quotes can be scraped to.

  def toString(self) -> str:
    rString = f"{self.name}:\n"
    rString += f"Scraping From: \t<#{self.quotesChannel}>\n"
    rString += f"Round Limit: \t{"None" if self.roundLimit < 1 else self.roundLimit}\n"
    rString += f"Game Type: \t\t{self.gameType.name.capitalize().replace("_", " ")}\n"
    rString += f"Using Aliases?: \t{self.allowAliases}\n"
    rString += f"Scraping From: \t{"Forever" if self.scrapeFrom < 0 else dt.fromtimestamp(self.scrapeFrom).strftime("%Y-%m-%d %H:%M")}\n"
    rString += f"Scraping To: \t{"Forever" if self.scrapeTo < 0 else dt.fromtimestamp(self.scrapeTo).strftime("%Y-%m-%d %H:%M")}\n"
    return rString
  # End of printRuleset()