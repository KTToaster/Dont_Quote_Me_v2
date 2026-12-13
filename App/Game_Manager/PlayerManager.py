## IMPORTS ##
import asyncio
from fnmatch import fnmatch

from App.Game_Manager import *
from App.Helpers import stringify_array
from App.Helpers.Response import Response, Status

## CLASSES ##
class PlayerManager():
  """Managers the players that can be quoted by the DQM bot.
  """
  ## VALUES ##
  all_players:dict[str,set[str]]  # All the players that are associated with this client and their aliases.
  active_players:set[str]         # The players that can currently be quoted.
  __lock:asyncio.Lock | None      # The lock that ensures the PlayerManager Object is not modified concurrently.  
  
  ## CONSTRUCTOR ##
  def __init__(self, all_players:dict[str,set[str]]={}, active_players:set[str]=set()):
    self.all_players=all_players
    self.active_players=active_players
    self.__lock = None
  # End of __init__()

  ## ACCESSORS ##
  def get_lock(self) -> asyncio.Lock:
    """Retrieves the lock for this PlayerManager Object.
    Returns:
      asyncio.Lock: The lock that ensures the PlayerManager Object is not modified concurrently. 
    """
    if self.__lock is None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of get_lock()

  async def get_active_players(self) -> dict[str,set[str]]:
    """Returns the list of active players and their associated aliases.
    Returns:
      dict[str,set[str]]: The list of active players and their associated aliases.
    """
    async with self.get_lock():
      return self.__get_active_players()
    # End of get_active_players()

  ## PUBLIC METHODS ##
  async def create_player(self, player:str) -> Response:
    """Adds a new player to the guild's list of players.
    Args:
      player (str): The name of the player to create.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      # Check player can be added
      if self.match_players(self.all_players, player, False, True):
        return Response(Status.BAD_REQUEST, f"Cannot add player as a player already has this name.")
      if len(self.all_players) > MAX_ACTIVE_PLAYERS:
        return Response(Status.FORBIDDEN, f"Maximum number of players reached. Max: {MAX_PLAYERS}.")

      self.all_players[player] = set()
      self.all_players[player].add(player)
      return Response(Status.OK, f"Created player \"{player}\".")
  # End of create_player()
  
  async def create_alias(self, player:str, alias:str, *flags:str) -> Response:
    """Adds an alias to an existing player.
    Args:
      player (str): The name of the player to add an alias to.
      alias (str): The alias to add to the player.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    # Check alias can be added
    async with self.get_lock():  
      if len(self.all_players[player]) >= MAX_ALIASES:
        return Response(Status.FORBIDDEN, f"Could not add \"{alias}\" to {player} as the alias limit has been reached.") 

      # Check alias is unique
      for name, existing in self.all_players.items():
        if alias in existing:
          if "force" in flags and alias != name:
            self.all_players[name].remove(alias)
          else: 
            return Response(Status.BAD_REQUEST, f"Could not add \"{alias}\" to {player}, as it already belongs to {name}.")

      # Add Alias
      self.all_players[player].add(alias)
      return Response(Status.OK, f"Added alias \"{alias}\" to {player}.")
  # End of create_alias()
  
  async def add_player(self, pattern:str, *flags:str) -> Response:
    """Adds a player to the list of people that can be quoted in the next game. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that can be quoted in the next game.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      message = ""

      # Find players matching the pattern
      for player in self.match_players(self.all_players, pattern, "strict" in flags, "raw" in flags):
        self.active_players.add(player)
        message += f"Added \"{player}\" to the next session.\n"

      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of add_player()

  async def delete_player(self, pattern:str, *flags:str) -> Response:
    """Removes a player from the game's database, including all of their aliases. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that should be deleted.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      message = ""
      # Find players matching the pattern
      for player in self.match_players(self.all_players, pattern, "strict" in flags, "raw" in flags):
        # Remove Players
        self.all_players.pop(player)
        if player in self.active_players:
          self.active_players.remove(player)
          message += f"Deleted player \"{player}\".\n"
          
      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of delete_player()

  async def delete_alias(self, pattern:str, *flags:str) -> Response:
    """Removes an alias associated to a player from the game's database. Does not remove player names. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify the aliases to be deleted.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      message = ""
      for name, aliases in self.all_players.items():
        if ((not "raw" in flags) and fnmatch(name.lower(), pattern)) or pattern == name:
          message += f"Found {name} but could not remove it as it is a name, not an alias."
          continue
        for alias in aliases:
          if ((not "raw" in flags) and fnmatch(alias.lower(), pattern)) or pattern == alias:
            self.all_players[name].remove(alias)
            message += f"Removed alias \"{alias}\" from \"{name}\".\n"

      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of delete_alias()

  async def remove_player(self, pattern:str, *flags:str) -> Response:
    """Removes a player from the list of people that can be quoted in the next game. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that should not be quoted in the next game.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      message = ""
      for player in self.match_players(self.__get_active_players(), pattern, "strict" in flags, "raw" in flags):
        self.active_players.remove(player)
        message += f"Removed {player}.\n"
      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of remove_player()

  async def list_players(self) -> Response:
    """Lists all the players associated with this client in the game's database.
    """
    async with self.get_lock():
      return Response(Status.OK, stringify_array(self.all_players.keys(), "\n"))
  # End of list_players()

  async def list_active_players(self) -> Response:
    """Lists all the players that will be quoted in the next game.
    """
    async with self.get_lock():
      return Response(Status.OK, stringify_array(self.active_players, "\n"))
  # End of list_active_players()

  async def inspect_player(self, pattern:str, *flags:str) -> Response:
    """Shows the details of a player, including all their aliases. Supports wildcards.
    Args:
      pattern (str): The pattern used to identify players that can be quoted in the next game.
      *flags (str):
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    async with self.get_lock():
      message = ""
      for player in self.match_players(self.all_players, pattern, "strict" in flags, "raw" in flags):
        message += f"{player}: {"Active" if player in self.active_players else "Inactive"}\n"
        message += f"AKA: {stringify_array(self.all_players[player])}\n\n"

      if(message == ""):
        return Response(Status.NOT_FOUND, f"No player(s) found matching \"{pattern}\".")
      return Response(Status.OK, message)
  # End of inspect_player()

  @staticmethod
  def match_players(players:dict[str,set[str]], pattern:str, strict:bool=False, raw:bool=False) -> set[str]:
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
        return {name.lower() for name in players if name.lower == pattern}
      return {name.lower() for name in players if fnmatch(name.lower(), pattern)}

    # Search for names in alias
    matches = set()
    for name, aliases in players.items():
      if raw:
        if any(alias.lower() == pattern for alias in aliases):
          matches.add(name)
      elif any(fnmatch(alias.lower(), pattern) for alias in aliases):
        matches.add(name)
    return matches
  # End of match_players()

  @staticmethod
  def get_player_by_alias(players:dict[str,set[str]], alias:str, strict:bool=False) -> str | None:
    alias = alias.lower()
    for name, aliases in players.items():
      if any(a.lower() == alias for a in aliases):
        return name
    return None
  # End of get_player_by_alias()

  ## PRIVATE METHODS ##
  def __get_active_players(self) -> dict[str,set[str]]:
    """A private version of `get_active_players()`, allowing the method to take place without requiring a lock.
    Returns:
      dict[str,set[str]]: The list of active players and their associated aliases.
    """
    res = {}
    for player in self.active_players:
      res[player] = self.all_players[player]
    return res
  # End of __get_active_players()
# End of PlayerManager