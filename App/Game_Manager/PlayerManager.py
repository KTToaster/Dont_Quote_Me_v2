## IMPORTS ##
import asyncio
from fnmatch import fnmatch

from App.Game_Manager import *
from App.Helpers import stringifyArray
from App.Helpers.Response import Response, Status

## CLASSES ##
class PlayerManager():
  """Managers the players that can be quoted by the DQM bot.
  """
  ## VALUES ##
  allPlayers:dict[str,set[str]] # All the players that are associated with this client and their aliases.
  activePlayers:set[str]        # The players that can currently be quoted.
  __lock:asyncio.Lock | None    # The lock that ensures the PlayerManager Object is not modified concurrently.  
  
  ## CONSTRUCTOR ##
  def __init__(self, allPlayers:dict[str,set[str]]={}, activePlayers:set[str]=set()):
    self.allPlayers=allPlayers
    self.activePlayers=activePlayers
    self.__lock = None
  # End of __init__()

  ## ACCESSORS ##
  async def getActivePlayers(self) -> dict[str,set[str]]:
    """Returns the list of active players and their associated aliases.
    Returns:
      dict[str,set[str]]: The list of active players and their associated aliases.
    """
    async with self.getLock():
      return self.__getActivePlayers()
    # End of getActivePlayers()

  def getLock(self) -> asyncio.Lock:
    """Retrieves the lock for this PlayerManager Object.
    Returns:
      asyncio.Lock: The lock that ensures the PlayerManager Object is not modified concurrently. 
    """
    if self.__lock == None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of getLock()
  
  ## PUBLIC METHODS ##
  async def createPlayer(self, player:str) -> Response:
    """Adds a new player to the guild's list of players.
    Args:
      player (str): The name of the player to create.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      # Check player can be added
      if self.__matchPlayers(player, False, True):
        return Response(Status.BAD_REQUEST, f"Cannot add player as a player already has this name.")
      if len(self.allPlayers) > MAX_ACTIVE_PLAYERS:
        return Response(Status.FORBIDDEN, f"Maximum number of players reached. Max: {MAX_PLAYERS}.")

      self.allPlayers[player] = set()
      self.allPlayers[player].add(player)
      return Response(Status.OK, f"Created player \"{player}\".")
  # End of createPlayer()
  
  async def createAlias(self, player:str, alias:str, *flags:str) -> Response:
    """Adds an alias to an existing player.
    Args:
      player (str): The name of the player to add an alias to.
      alias (str): The alias to add to the player.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    # Check alias can be added
    async with self.getLock():  
      if len(self.allPlayers[player]) >= MAX_ALIASES:
        return Response(Status.FORBIDDEN, f"Could not add \"{alias}\" to {player} as the alias limit has been reached.") 

      # Check alias is unique
      for name, existingAliases in self.allPlayers.items():
        if alias in existingAliases:
          if "force" in flags and alias != name:
            self.allPlayers[name].remove(alias)
          else: 
            return Response(Status.BAD_REQUEST, f"Could not add \"{alias}\" to {player}, as it already belongs to {name}.")

      # Add Alias
      self.allPlayers[player].add(alias)
      return Response(Status.OK, f"Added alias \"{alias}\" to {player}.")
  # End of createAlias()
  
  async def addPlayer(self, pattern:str, *flags:str) -> Response:
    """Adds a player to the list of people that can be quoted in the next game. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that can be quoted in the next game.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      message = ""

      # Find players matching the pattern
      for player in self.__matchPlayers(pattern, "strict" in flags, "raw" in flags):
        self.activePlayers.add(player)
        message += f"Added \"{player}\" to the next session.\n"

      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of addPlayer()

  async def deletePlayer(self, pattern:str, *flags:str) -> Response:
    """Removes a player from the game's database, including all of their aliases. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that should be deleted.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      message = ""
      # Find players matching the pattern
      for player in self.__matchPlayers(pattern, "strict" in flags, "raw" in flags):
        # Remove Players
        self.allPlayers.pop(player)
        if player in self.activePlayers:
          self.activePlayers.remove(player)
          message += f"Deleted player \"{player}\".\n"
          
      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of deletePlayer()

  async def deleteAlias(self, pattern:str, *flags:str) -> Response:
    """Removes an alias associated to a player from the game's database. Does not remove player names. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify the aliases to be deleted.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      message = ""
      for name, aliases in self.allPlayers.items():
        if ((not "raw" in flags) and fnmatch(name.lower(), pattern)) or pattern == name:
          message += f"Found {name} but could not remove it as it is a name, not an alias."
          continue
        for alias in aliases:
          if ((not "raw" in flags) and fnmatch(alias.lower(), pattern)) or pattern == alias:
            self.allPlayers[name].remove(alias)
            message += f"Removed alias \"{alias}\" from \"{name}\".\n"

      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of deleteAlias()

  async def removePlayer(self, pattern:str, *flags:str) -> Response:
    """Removes a player from the list of people that can be quoted in the next game. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that should not be quoted in the next game.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      message = ""
      for player in self.__matchPlayersActive(pattern, "strict" in flags, "raw" in flags):
        self.activePlayers.remove(player)
        message += f"Removed {player}.\n"
      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of removePlayer()

  async def listPlayers(self) -> Response:
    """Lists all the players associated with this client in the game's database.
    """
    async with self.getLock():
      return Response(Status.OK, stringifyArray(self.allPlayers.keys(), "\n"))
  # End of listPlayers()

  async def listActivePlayers(self) -> Response:
    """Lists all the players that will be quoted in the next game.
    """
    async with self.getLock():
      return Response(Status.OK, stringifyArray(self.activePlayers, "\n"))
  # End of listActivePlayers()

  async def inspectPlayer(self, pattern:str, *flags:str) -> Response:
    """Shows the details of a player, including all their aliases. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that can be quoted in the next game.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.getLock():
      message = ""
      for player in self.__matchPlayers(pattern, "strict" in flags, "raw" in flags):
        message += f"{player}: {"Active" if player in self.activePlayers else "Inactive"}\n"
        message += f"AKA: {stringifyArray(self.allPlayers[player])}\n\n"

      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of inspectPlayer()

  ## PRIVATE METHODS ##
  def __matchPlayers(self, pattern:str, strict:bool=False, raw:bool=False) -> set[str]:
    """Finds the players that match a given pattern (Case insensitive).
    Args:
      pattern (str): The pattern to match a name or alias to. Supports * and ? wildcards (see fnmatch).
      strict (bool): Whether or not to only match against names, not aliases. Defaults to False.
      raw (bool): Whether or not to treat the pattern as a raw string. Defaults to False.
    Returns:
      list[str]: The names (dict keys) of all matching players.
    """
    pattern = pattern.lower() 

    if strict: # Search for names in keys
      if raw:
        return {name.lower() for name in self.allPlayers if name.lower == pattern}
      return {name.lower() for name in self.allPlayers if fnmatch(name.lower(), pattern)}

    # Search for names in alias
    players = set()
    for name, aliases in self.allPlayers.items():
      if raw:
        if any(alias.lower() == pattern for alias in aliases):
          players.add(name)
      elif any(fnmatch(alias.lower(), pattern) for alias in aliases):
        players.add(name)
    return players
  # End of __matchPlayers()

  def __matchPlayersActive(self, pattern:str, strict:bool=False, raw:bool=False) -> set[str]:
    """Finds the active players that match a given pattern (Case insensitive).
    Args:
      pattern (str): The pattern to match a name or alias to. Supports * and ? wildcards (see fnmatch).
      strict (bool): Whether or not to only match against names, not aliases. Defaults to False.
      raw (bool): Whether or not to treat the pattern as a raw string. Defaults to False.
    Returns:
      list[str]: The names (dict keys) of all matching players.
    """
    pattern = pattern.lower() 
    activePlayers = self.__getActivePlayers()

    if strict: # Search for names in keys
      if raw:
        return {name.lower() for name in activePlayers if name.lower == pattern}
      return {name.lower() for name in activePlayers if fnmatch(name.lower(), pattern)}

    players = set()
    for name, aliases in activePlayers.items():
      if raw:
        if any(alias.lower() == pattern for alias in aliases):
          players.add(name)
      elif any(fnmatch(alias.lower(), pattern) for alias in aliases):
        players.add(name)
    return players
  # End of __matchPlayersActive()

  def __getActivePlayers(self) -> dict[str,set[str]]:
    """A private version of `getActivePlayers()`, allowing the method to take place without requiring a lock.
    Returns:
      dict[str,set[str]]: The list of active players and their associated aliases.
    """
    res = {}
    for player in self.activePlayers:
      res[player] = self.allPlayers[player]
    return res
  # End of foo()
# End of PlayerManager