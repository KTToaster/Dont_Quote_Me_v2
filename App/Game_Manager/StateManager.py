## IMPORTS ##
import asyncio
from datetime import datetime

from discord import Guild

from App.Discord_Bot.Scraper import Scraper
from App.Game_Manager.SettingsManager import Ruleset
from App.Helpers.Quote import Quote
from App.Helpers.Response import Response, Status

## CLASSES ##
class StateManager():
  """Handles the game state of the current DQM game.
  """
  ## VALUES ##
  last_quote:Quote | None     # The last quote that was used in the game
  settings:Ruleset            # The rules that the game has to follow.
  players:dict[str,set[str]]  # The players that can be quoted.
  round_number:int            # The round number the game is on.
  scraper:Scraper             # The scraper attached to this object.
  __lock:asyncio.Lock | None  # The lock that ensures the StateManager Object is not modified concurrently.  

  ## CONSTRUCTOR ##
  def __init__(self, guild:Guild, settings:Ruleset, players:dict[str,set[str]]):
    self.last_quote = None
    self.settings = settings
    self.players = players
    self.round_number = 0
    self.scraper = Scraper(guild, self.settings, self.players)
    self.__lock = None
    # TODO: check if there are quotes in the SQLlite DB before scraping new ones.
    # self.scraper.scrape_quotes()
  # End of __init__()
  
  ## ACCESSORS ##
  def get_lock(self) -> asyncio.Lock:
    """Retrieves the lock for this StateManager Object.
    Returns:
      asyncio.Lock: The lock that ensures the StateManager Object is not modified concurrently. 
    """
    if self.__lock is None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of get_lock()

  ## PUBLIC METHODS ##
  async def play(self) -> Response:
    """Runs the next round of the current game.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if(self.settings.quotes_channel is None):
        return Response(Status.FAILED_DEPENDENCY, "Cannot get quotes as the Quote Channel is undefined. Use /help settings for more information.")

      self.round_number += 1
      if self.round_number > self.settings.round_limit:
        return self.__end_game()

      quote = await self.scraper.pop_quote()
      if quote is None:
        return self.__end_game()
      
      res = Response(Status.OK, self.__reveal_last_quote() + f"Round {self.round_number}:\n\"" + quote.quote + "\"")
      self.last_quote = quote
      return res
  # End of nextRound()

  async def show_context(self) -> Response:
    """Returns the context of the most recently returned quote.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if self.last_quote is not None:
        return Response(Status.OK, self.last_quote.context)
      return Response(Status.FAILED_DEPENDENCY, "No quote to get the context of.")
  # End of show_context()
  
  async def end_game(self) -> Response:
    """Ends the current game, resetting the available quotes.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      return self.__end_game()
  # End of end_game()

  ## PRIVATE METHODS ##
  def __reveal_last_quote(self) -> str:
    """Prints the details of the last quote as a formatted string.
    Returns:
      str: The formatted string constructed from the last quote's details.
    """
    lastDetails = ""
    if self.last_quote is not None:
      lastDetails += "Player: " + self.last_quote.quoted + "\n"
      if self.last_quote.context is not None:
        lastDetails += "Context: " + self.last_quote.context + "\n"
      lastDetails += "Sent: " + datetime.fromtimestamp(self.last_quote.sent).strftime('%Y-%m-%d %H:%M:%S') + "\n\n"
    return lastDetails
  # End of __fetchQuotes()

  def __end_game(self) -> Response:
    """A private version of `end_game()`, allowing the method to take place without requiring a lock.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    self.scraper.clear_quotes()
    return Response(Status.OK, self.__reveal_last_quote() + "Game Over. Thank you for playing.")
# End of StateManager