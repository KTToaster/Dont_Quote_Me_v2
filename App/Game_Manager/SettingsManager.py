## IMPORTS ##
import asyncio
from datetime import datetime as dt
from fnmatch import fnmatch

from App.Game_Manager import *
from App.Helpers.Response import Response, Status
from App.Helpers.Ruleset import Ruleset

## CLASSES ##
class SettingsManager():
  """Manages the settings for the next DQM game.
  """
  ## VALUES ##
  rulesets:dict[str,Ruleset]  # The list of all rulesets associated with this client, and their respective values.
  activeRuleset:str           # The name of the currently active ruleset.
  __lock:asyncio.Lock | None  # The lock that ensures the SettingsManager Object is not modified concurrently.  

  ## CONSTRUCTOR ##
  def __init__(self, rulesets:dict[str,Ruleset]|None=None, activeRuleset:str="Default"):
    self.__lock = None
    if rulesets == None:
      rulesets = {"Default": Ruleset(name="Default")}
    self.rulesets = rulesets

    if activeRuleset in self.rulesets: 
      self.activeRuleset = activeRuleset
    else:
      self.activeRuleset = "Default"
  # End of __init__()

  ## ACCESSORS ##
  def getLock(self) -> asyncio.Lock:
    """Retrieves the lock for this SettingsManager Object.
    Returns:
      asyncio.Lock: The lock that ensures the SettingsManager Object is not modified concurrently. 
    """
    if self.__lock == None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of getLock()

  async def getActiveRuleset(self) -> Ruleset:
    """Returns the ruleset object of the active ruleset.
    Returns:
      Ruleset: The active ruleset object.
    """
    async with self.getLock():
      return self.__getActiveRuleset()
  # End of getActiveRuleset()

  ## PUBLIC METHODS ##
  async def saveRuleset(self, name:str|None) -> Response:
    """Saves the current ruleset to the game's database.
    Args:
      name (str | None): The name to save the ruleset as. Overwrites the current ruleset if none.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if name == None or name == "":
        self.rulesets[self.activeRuleset] = self.__getActiveRuleset()
        return Response(Status.OK, f"Updated \"{self.activeRuleset}\" to current rules.")
      if not name in self.rulesets and len(self.rulesets)+1 > MAX_RULESETS:
        return Response(Status.FORBIDDEN, f"Could not create new ruleset \"{name}\" from current rules as the maximum number of rulesets ({MAX_RULESETS}) has been reached.")
      self.rulesets[name] = self.__getActiveRuleset()
      return Response(Status.OK, f"Updated \"{self.activeRuleset}\" to current rules.")
  # End of saveRuleset()

  async def loadRuleset(self, name:str) -> Response:
    """Sets the current ruleset to match one in the game's database.
    Args:
      name (str): The name of the ruleset to set as the current ruleset.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if not name in self.rulesets:
        return Response(Status.BAD_REQUEST, f"Could not load ruleset \"{name}\" as it does not exist.")
      self.activeRuleset = name
      return Response(Status.OK, f"Using ruleset \"{name}\".")
  # End of loadRuleset()

  async def deleteRuleset(self, pattern:str, *flags:str) -> Response:
    """Removes a ruleset from the game's database. Supports wildcards.
    Args:
      pattern (str): The pattern of rulesets to delete.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      toDelete = []
      message = ""
      # Collect rulesets that need to be deleted
      for ruleset in self.rulesets:
        if ((not "raw" in flags) and fnmatch(ruleset, pattern)) or pattern == ruleset:
          if ruleset == "Default":
            message += "Cannot delete Default ruleset.\n"
            continue
          if ruleset == self.activeRuleset and not "force" in flags:
            message += f"Cannot delete active ruleset (\"{ruleset}\"). Use --force to delete the active ruleset.\n"
            continue
        toDelete.append(ruleset)

      # Delete rulesets that need to be deleted - kept separate from collection so that it doesn't modify the list as it is being iterated over. 
      for ruleset in toDelete:
        self.rulesets.pop(ruleset)
        message += f"Deleted ruleset \"{ruleset}\".\n"

      # Set the missing ruleset if the active one is deleted.
      if self.activeRuleset not in self.rulesets:
        self.activeRuleset = "Default"
        message += f"Active ruleset: \"Default\"."
      return Response(Status.OK, message)
  # End of deleteRuleset()

  async def listRulesets(self) -> Response:
    """Returns the names of all the rulesets associated with this guild.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      message = ""
      for ruleset in self.rulesets:
        message += ruleset + "\n"
      return Response(Status.OK, message)
  # End of listRulesets()

  async def inspectRuleset(self, pattern:str|None, *flags) -> Response:
    """Returns the details of a ruleset from the game's database. Supports wildcards.
    Args:
      pattern (str): The pattern of rulesets to retrieve details on. Returns details on the active ruleset if None.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    if pattern == None or pattern == "":
      async with self.getLock():
        return Response(Status.OK, self.__getActiveRuleset().toString())
    message = ""

    async with self.getLock():
      for name, ruleset in self.rulesets.items():
        if ((not "raw" in flags) and fnmatch(name, pattern)) or pattern == name:
          message += ruleset.toString() + "\n"
    return Response(Status.OK, message)
  # End of inspectRuleset()

  async def setQuoteChannel(self, channel:str) -> Response:
    """Sets the channel that the bot scrapes quote from.
    Args:
      channel (str): The ID of the channel to scrape quotes from.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      # TODO: Check if channel exists
      self.__getActiveRuleset().quotesChannel = int(channel[2:-1])
      return Response(Status.OK, f"Set Quotes Channel to \"{channel}\".")
  # End of setQuoteChannel()

  async def setRoundLimit(self, limit:int|None) -> Response:
    """Limits the number of rounds the next session can have.
    Args:
      limit (int | None): The number of rounds the next session can have.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if limit == None or limit < 0:
        self.__getActiveRuleset().roundLimit = -1
        return Response(Status.OK, "Removed round Limit")
      self.__getActiveRuleset().roundLimit = limit
      return Response(Status.OK, f"Set round limit to {limit}")
  # End of setRoundLimit()

  async def allowAliases(self, allow:bool) -> Response:
    """Sets whether or not the next session should scrape quotes with aliases of players, or just player names.
    Args:
      allow (bool): whether or not the next session should scrape quotes with aliases of players, or just player names.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      self.__getActiveRuleset().allowAliases = allow
      if allow:
        return Response(Status.OK, f"Aliases Allowed.")
      return Response(Status.OK, f"Aliases Disallowed.")
  # End of allowAliases()

  async def setScrapeFrom(self, scrapeFrom:int|None) -> Response:
    """Sets the date and time to scrape dates from.
    Args:
      scrapeFrom (int | None): The Unix timestamp of the date and time to scrape from.  
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if scrapeFrom == None:
        self.__getActiveRuleset().scrapeFrom = -1
        return Response(Status.OK, "Scraping from 0000-01-01 00:00:00")
      self.__getActiveRuleset().scrapeFrom = scrapeFrom
      return Response(Status.OK, f"Scraping from {dt.fromtimestamp(scrapeFrom).strftime('%Y-%m-%d %H:%M:%S')}.") 
  # End of setScrapeFrom()

  async def setScrapeTo(self, scrapeTo:int|None) -> Response:
    """Sets the date and time to scrape dates from.
    Args:
      scrapeTo (int | None): The Unix timestamp of the date and time to scrape to.  
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      if scrapeTo == None:
        self.__getActiveRuleset().scrapeTo = -1
        return Response(Status.OK, "Scraping to 9999-12-31 23:59:59")
      self.__getActiveRuleset().scrapeTo = scrapeTo
      return Response(Status.OK, f"Scraping to {dt.fromtimestamp(scrapeTo).strftime('%Y-%m-%d %H:%M:%S')}.")
  # End of setScrapeTo()

  ## PRIVATE METHODS ##
  def __getActiveRuleset(self) -> Ruleset:
    """A private version of `getActiveRuleset()`, allowing the method to take place without requiring a lock.
    Returns:
      Ruleset: The active ruleset object.
    """
    return self.rulesets[self.activeRuleset]
  # End of __getActiveRuleset()
# End of SettingsManager