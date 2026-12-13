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
  active_ruleset:str           # The name of the currently active ruleset.
  __lock:asyncio.Lock | None  # The lock that ensures the SettingsManager Object is not modified concurrently.  

  ## CONSTRUCTOR ##
  def __init__(self, rulesets:dict[str,Ruleset]|None=None, active_ruleset:str="Default"):
    self.__lock = None
    if rulesets is None:
      rulesets = {"Default": Ruleset(name="Default")}
    self.rulesets = rulesets

    if active_ruleset in self.rulesets: 
      self.active_ruleset = active_ruleset
    else:
      self.active_ruleset = "Default"
  # End of __init__()

  ## ACCESSORS ##
  def get_lock(self) -> asyncio.Lock:
    """Retrieves the lock for this SettingsManager Object.
    Returns:
      asyncio.Lock: The lock that ensures the SettingsManager Object is not modified concurrently. 
    """
    if self.__lock is None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of get_lock()

  async def get_active_ruleset(self) -> Ruleset:
    """Returns the ruleset object of the active ruleset.
    Returns:
      Ruleset: The active ruleset object.
    """
    async with self.get_lock():
      return self.__get_active_ruleset()
  # End of get_active_ruleset()

  ## PUBLIC METHODS ##
  async def save_ruleset(self, name:str|None) -> Response:
    """Saves the current ruleset to the game's database.
    Args:
      name (str | None): The name to save the ruleset as. Overwrites the current ruleset if none.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if name is None or name == "":
        self.rulesets[self.active_ruleset] = self.__get_active_ruleset()
        return Response(Status.OK, f"Updated \"{self.active_ruleset}\" to current rules.")
      if not name in self.rulesets and len(self.rulesets)+1 > MAX_RULESETS:
        return Response(Status.FORBIDDEN, f"Could not create new ruleset \"{name}\" from current rules as the maximum number of rulesets ({MAX_RULESETS}) has been reached.")
      self.rulesets[name] = self.__get_active_ruleset()
      return Response(Status.OK, f"Updated \"{self.active_ruleset}\" to current rules.")
  # End of save_ruleset()

  async def load_ruleset(self, name:str) -> Response:
    """Sets the current ruleset to match one in the game's database.
    Args:
      name (str): The name of the ruleset to set as the current ruleset.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if not name in self.rulesets:
        return Response(Status.BAD_REQUEST, f"Could not load ruleset \"{name}\" as it does not exist.")
      self.active_ruleset = name
      return Response(Status.OK, f"Using ruleset \"{name}\".")
  # End of load_ruleset()

  async def delete_ruleset(self, pattern:str, *flags:str) -> Response:
    """Removes a ruleset from the game's database. Supports wildcards.
    Args:
      pattern (str): The pattern of rulesets to delete.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      to_delete = set()
      message = ""
      # Collect rulesets that need to be deleted
      for ruleset in self.rulesets:
        if ((not "raw" in flags) and fnmatch(ruleset, pattern)) or pattern == ruleset:
          if ruleset == "Default":
            message += "Cannot delete Default ruleset.\n"
            continue
          if ruleset == self.active_ruleset and not "force" in flags:
            message += f"Cannot delete active ruleset (\"{ruleset}\"). Use --force to delete the active ruleset.\n"
            continue
        to_delete.add(ruleset)

      # Delete rulesets that need to be deleted - kept separate from collection so that it doesn't modify the list as it is being iterated over. 
      for ruleset in to_delete:
        self.rulesets.pop(ruleset)
        message += f"Deleted ruleset \"{ruleset}\".\n"
      del to_delete

      # Set the missing ruleset if the active one is deleted.
      if self.active_ruleset not in self.rulesets:
        self.active_ruleset = "Default"
        message += f"Active ruleset: \"Default\"."
      return Response(Status.OK, message)
  # End of delete_ruleset()

  async def list_rulesets(self) -> Response:
    """Returns the names of all the rulesets associated with this guild.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      message = ""
      for ruleset in self.rulesets:
        message += ruleset + "\n"
      return Response(Status.OK, message)
  # End of list_rulesets()

  async def inspect_ruleset(self, pattern:str|None, *flags) -> Response:
    """Returns the details of a ruleset from the game's database. Supports wildcards.
    Args:
      pattern (str): The pattern of rulesets to retrieve details on. Returns details on the active ruleset if None.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    if pattern is None or pattern == "":
      async with self.get_lock():
        return Response(Status.OK, self.__get_active_ruleset().toString())
    message = ""

    async with self.get_lock():
      for name, ruleset in self.rulesets.items():
        if ((not "raw" in flags) and fnmatch(name, pattern)) or pattern == name:
          message += ruleset.toString() + "\n"
    return Response(Status.OK, message)
  # End of inspect_ruleset()

  async def set_quote_channel(self, channel:str) -> Response:
    """Sets the channel that the bot scrapes quote from.
    Args:
      channel (str): The ID of the channel to scrape quotes from.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      # TODO: Check if channel exists
      self.__get_active_ruleset().quotes_channel = int(channel[2:-1])
      return Response(Status.OK, f"Set Quotes Channel to \"{channel}\".")
  # End of set_quote_channel()

  async def set_round_limit(self, limit:int|None) -> Response:
    """Limits the number of rounds the next session can have.
    Args:
      limit (int | None): The number of rounds the next session can have.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if limit is None or limit < 0:
        self.__get_active_ruleset().round_limit = -1
        return Response(Status.OK, "Removed round Limit")
      self.__get_active_ruleset().round_limit = limit
      return Response(Status.OK, f"Set round limit to {limit}")
  # End of set_round_limit()

  async def allow_aliases(self, allow:bool) -> Response:
    """Sets whether or not the next session should scrape quotes with aliases of players, or just player names.
    Args:
      allow (bool): whether or not the next session should scrape quotes with aliases of players, or just player names.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      self.__get_active_ruleset().allow_aliases = allow
      if allow:
        return Response(Status.OK, f"Aliases Allowed.")
      return Response(Status.OK, f"Aliases Disallowed.")
  # End of allow_aliases()

  async def set_scrape_from(self, scrape_from:float|None) -> Response:
    """Sets the date and time to scrape dates from.
    Args:
      scrape_from (int | None): The Unix timestamp of the date and time to scrape from.  
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if scrape_from is None:
        self.__get_active_ruleset().scrape_from = -1
        return Response(Status.OK, "Scraping from 0000-01-01 00:00:00")
      self.__get_active_ruleset().scrape_from = scrape_from
      return Response(Status.OK, f"Scraping from {dt.fromtimestamp(scrape_from).strftime('%Y-%m-%d %H:%M:%S')}.") 
  # End of set_scrape_from()

  async def set_scrape_to(self, scrape_to:float|None) -> Response:
    """Sets the date and time to scrape dates from.
    Args:
      scrape_to (int | None): The Unix timestamp of the date and time to scrape to.  
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      if scrape_to is None:
        self.__get_active_ruleset().scrape_to = -1
        return Response(Status.OK, "Scraping to 9999-12-31 23:59:59")
      self.__get_active_ruleset().scrape_to = scrape_to
      return Response(Status.OK, f"Scraping to {dt.fromtimestamp(scrape_to).strftime('%Y-%m-%d %H:%M:%S')}.")
  # End of set_scrape_to()

  ## PRIVATE METHODS ##
  def __get_active_ruleset(self) -> Ruleset:
    """A private version of `get_active_ruleset()`, allowing the method to take place without requiring a lock.
    Returns:
      Ruleset: The active ruleset object.
    """
    return self.rulesets[self.active_ruleset]
  # End of __get_active_ruleset()
# End of SettingsManager