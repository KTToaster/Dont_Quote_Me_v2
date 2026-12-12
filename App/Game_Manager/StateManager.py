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
  lastQuote:Quote|None            # The last quote that was used in the game
  settings:Ruleset                # The rules that the game has to follow.
  players:dict[str,set[str]]      # The players that can be quoted.
  roundNumber:int                 # The round number the game is on.
  scraper:Scraper                 # The scraper attached to this object.
  __lock:asyncio.Lock | None      # The lock that ensures the StateManager Object is not modified concurrently.  

  ## CONSTRUCTOR ##
  def __init__(self, guild:Guild, settings:Ruleset, players:dict[str,set[str]]):
    self.lastQuote = None
    self.settings = settings
    self.players = players
    self.roundNumber = 0
    self.scraper = Scraper(guild, self.settings, self.players)
    self.__lock = None
    # TODO: check if there are quotes in the SQLlite DB before scraping new ones.
    # self.scraper.scrapeQuotes()
  # End of __init__()
  
  ## ACCESSORS ##
  def getLock(self) -> asyncio.Lock:
    """Retrieves the lock for this StateManager Object.
    Returns:
      asyncio.Lock: The lock that ensures the StateManager Object is not modified concurrently. 
    """
    if self.__lock is None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of getLock()

  ## PUBLIC METHODS ##
  async def play(self) -> Response:
    """Runs the next round of the current game.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if(self.settings.quotesChannel is None):
        return Response(Status.FAILED_DEPENDENCY, "Cannot get quotes as the Quote Channel is undefined. Use /help settings for more information.")

      self.roundNumber += 1
      if self.roundNumber > self.settings.roundLimit:
        return self.__endGame()

      quote = await self.scraper.popQuote()
      if quote is None:
        return self.__endGame()
      
      res = Response(Status.OK, self.__lastQuoteToString() + f"Round {self.roundNumber}:\n\"" + quote.quote + "\"")
      self.lastQuote = quote
      return res
  # End of nextRound()

  async def showContext(self) -> Response:
    """Returns the context of the most recently returned quote.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if self.lastQuote is not None:
        return Response(Status.OK, self.lastQuote.context)
      return Response(Status.FAILED_DEPENDENCY, "No quote to get the context of.")
  # End of showContext()
  
  async def endGame(self) -> Response:
    """Ends the current game, resetting the available quotes.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      return self.__endGame()
  # End of endGame()

  ## PRIVATE METHODS ##
  def __lastQuoteToString(self) -> str:
    """Prints the details of the last quote as a formatted string.
    Returns:
      str: The formatted string constructed from the last quote's details.
    """
    lastDetails = ""
    if self.lastQuote is not None:
      lastDetails += "Player: " + self.lastQuote.quoted + "\n"
      if self.lastQuote.context is not None:
        lastDetails += "Context: " + self.lastQuote.context + "\n"
      lastDetails += "Sent: " + datetime.fromtimestamp(self.lastQuote.sent).strftime('%Y-%m-%d %H:%M:%S') + "\n\n"
    return lastDetails
  # End of __fetchQuotes()

  def __endGame(self) -> Response:
    """A private version of `endGame()`, allowing the method to take place without requiring a lock.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    self.scraper.clearQuotes()
    return Response(Status.OK, self.__lastQuoteToString() + "Game Over. Thank you for playing.")
# End of StateManager