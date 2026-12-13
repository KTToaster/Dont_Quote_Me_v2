## IMPORTS ##
import shlex
import asyncio
from discord import Guild
from discord.abc import MessageableChannel
from discord.message import Message
from time import time

from App.Command_Manager.Help_Registry import HELP_REGISTER, _help
from App.Command_Manager.Player_Registry import PLAYER_REGISTER
from App.Command_Manager.Settings_Registry import SETTINGS_REGISTER
from App.Command_Manager.State_Registry import STATE_REGISTER
from App.Database.MySQLClient import MySQLClient
from App.Discord_Bot import SYNC_TIMER
from App.Game_Manager.SettingsManager import Ruleset, SettingsManager
from App.Game_Manager.PlayerManager import PlayerManager
from App.Game_Manager.StateManager import StateManager
from App.Helpers.Response import *
from App.Helpers.Ruleset import *

## CLASSES ##
class Client():
  """Handles communication for a specific guild/Discord server.
  """
  ## VALUES ##
  guild:Guild                           # The guild object that this Client is managing.
  players:PlayerManager | None          # The object that handles the players for this guild.
  settings:SettingsManager | None       # The object that handles the settings for this guild.
  state:StateManager | None             # The object that handles the game state for this guild.
  last_activity:float                   # The last time the guild was communicated with.
  __sync_task:asyncio.Task[None] | None # The task that the __sync() function runs in.
  __manager_lock:asyncio.Lock | None    # The lock that ensures the GameManagers are not modified concurrently. 

  ## CONSTRUCTOR ##
  def __init__(self, guild:Guild|None):
    """Creates a Client Object.
    Args:
      id (int): The ID of the guild that is being communicated with.
    """
    if guild is None:
      raise AttributeError("Guild cannot be None.")
    self.guild = guild
    self.players = None
    self.settings = None
    self.state = None
    self.last_activity = time()
    self.__sync_task = None
    
    if self.__sync_task is None or self.__sync_task.done():
      self.__sync_task = asyncio.create_task(self.__sync(), name=f"sync_{self.guild.id}")
  # End of __init__()
  
  ## PUBLIC METHODS ##
  async def on_message(self, message:Message) -> None:
    """Handles a message being sent to the discord server associated with this client.
    Args:
      message (Message): The message that has been sent to the client.
    """
    # Get commands and params
    tokens = shlex.split(message.content)[1:]
    if len(tokens) == 0:
      await self.send_message(message.channel, _help([]))
      return
    tokens[0] = tokens[0].lower()

    if (handler := HELP_REGISTER.get(tokens[0])) is not None:
      res = handler(tokens[1:])
    elif (handler := PLAYER_REGISTER.get(tokens[0])) is not None:
      if(self.state is None):
        res = await handler(await self.__get_players(), tokens[1:])
      else:
        res = Response(Status.FORBIDDEN, "Player details cannot be modified during a game. Use /end to end the current session and modify players.")
    elif (handler := SETTINGS_REGISTER.get(tokens[0])) is not None:
      if(self.state is None):
        res = await handler(await self.__get_settings(), tokens[1:])
      else:
        res = Response(Status.FORBIDDEN, "Settings cannot be modified during a game. Use /end to end the current session and modify settings.")
    elif (handler := STATE_REGISTER.get(tokens[0])) is not None:
      res = await handler(await self.__get_state())
      if tokens[0] == "/end" and res.status == 200:
        await self.deload_state()
    else:
      res = Response(Status.BAD_REQUEST, f"Unknown command \"{tokens[0]}\". Use /help for a list of commands.")
        
    if isinstance(res, list):
      for r in res:
        await self.send_message(message.channel, r)
    else:
      await self.send_message(message.channel, res)
  # End of on_message()

  async def send_message(self, channel:MessageableChannel, message:Response) -> None:
    """Sends a message to the discord guid associated with this client. 
    Args:
      channel (TextChannel): The channel to send the message to.
      message (Response): The message to send to the channel.
    """
    await channel.send(message.message)
  # End of send_message()

  async def deload_players(self) -> None:
    """Saves the cached PlayerManager to the Database and removes it from memory.
    """
    async with self.__get_manager_lock():
      if self.players is None:
        return
      await self.__sync_players()
      self.players = None
  # End of __deload_players()

  async def deload_settings(self) -> None:
    """Saves the cached SettingsManager to the Database and removes it from memory.
    """
    async with self.__get_manager_lock():
      if self.settings is None:
        return
      await self.__sync_settings()
      self.settings = None
  # End of __deload_settings()

  async def deload_state(self) -> None:
    """Removes the cached StateManager from memory.
    """
    async with self.__get_manager_lock():
      self.state = None
  # End of __deload_state()

  async def stop_sync(self) -> None:
    """Stops the `__sync()` Task for this Client.
    """
    if self.__sync_task is None:
      return
    self.__sync_task.cancel()
    try:
      await self.__sync_task
    except asyncio.CancelledError:
      pass
    self.__sync_task = None
  # End of stop_sync()

  ## PRIVATE METHODS ##
  async def __get_players(self) -> PlayerManager:
    """Returns the current PlayerManager for this Client. 
    If the PlayerManager is not cached, it will load it from the database and cache it.
    If there is no PlayerManager in the database, it will create a new one and cache it.
    Returns:
      PlayerManager: The current PlayerManager for this client.
    """
    if self.players is not None:
      return self.players
    all_players:dict[str,set[str]] = {}
    active_players = set()
    db = MySQLClient()
    for name, is_active, alias in await db.fetch_all(
    """SELECT p.player_name, p.is_active, a.alias_name 
    FROM players AS p LEFT JOIN aliases AS a 
    ON a.guild_id = p.guild_id AND a.player_name = p.player_name 
    WHERE p.guild_id = %s""", (self.guild.id,)):
      if name not in all_players:
        all_players[name] = {name}
      all_players[name].add(alias)
      if is_active:
        active_players.add(name)
    await db.disconnect()
    self.players = PlayerManager(all_players, active_players)
    return self.players
  # End of __get_players()

  async def __get_settings(self) -> SettingsManager:
    """Returns the current SettingsManager for this Client. 
    If the SettingsManager is not cached, it will load it from the database and cache it.
    If there is no SettingsManager in the database, it will create a new one and cache it.
    Returns:
      SettingsManager: The current SettingsManager for this client.
    """
    if self.settings is not None:
      return self.settings
    rulesets:dict[str, Ruleset] = {}
    active_ruleset = "Default"
    db = MySQLClient()
    for name, is_active, round_limit, gamemode, allow_aliases, quotes_channel, scrape_from, scrape_to in await db.fetch_all(
    "SELECT * FROM rulesets WHERE guild_id = %s", (self.guild.id,)):
      rulesets[name] = Ruleset(quotes_channel, name, round_limit, Gamemode(gamemode), allow_aliases, scrape_from, scrape_to)
      if is_active:
        active_ruleset = name
    await db.disconnect()
    self.settings = SettingsManager(rulesets, active_ruleset)
    return self.settings
  # End of __get_settings()

  async def __get_state(self) -> StateManager:
    """Returns the current StateManager for this Client.
    Un-caches the current PlayerManager and SettingsManager, as they cannot be accessed during gameplay.
    Returns:
      StateManager: The current StateManager for this Client.
    """
    if self.state is not None:
      return self.state
    self.state = StateManager(self.guild, await (await self.__get_settings()).get_active_ruleset(), await (await self.__get_players()).get_active_players())
    await self.deload_players()
    await self.deload_settings()
    return self.state
  # End of __get_state()

  async def __sync_players(self) -> None:
    """Updates the database with the changes made to the cache PlayerManager object. 
    """
    if self.players is None:
      return
    # Serialise PlayerManager Object
    player_vals = []
    alias_vals = []
    async with self.players.get_lock():
      for name, aliases in self.players.all_players.items():
        player_vals.append((self.guild.id, name, name in self.players.active_players))
        for alias in aliases:
          alias_vals.append((self.guild.id, alias, name))
      # Update Database
      db = MySQLClient()
      await db.execute("DELETE FROM players WHERE guild_id = %s", (self.guild.id,), commit=False)
      if player_vals != []:
        await db.execute_many("""INSERT INTO players 
        (guild_id, player_name, is_active) 
        VALUES (%s, %s, %s);""", player_vals, False)
      if alias_vals != []:
        await db.execute_many("""INSERT INTO aliases 
        (guild_id, alias_name, player_name) 
        VALUES (%s, %s, %s);""", alias_vals)
      await db.disconnect()
  # End of __sync_players()

  async def __sync_settings(self) -> None:
    """Updates the database with the changes made to the cache SettingsManager object. 
    """
    if self.settings is None:
      return
    # Serialise Settings Object
    ruleset_vals = []
    async with self.settings.get_lock():
      db = MySQLClient()
      for name, ruleset in self.settings.rulesets.items():
        ruleset_vals.append((
          self.guild.id, 
          name, 
          name==self.settings.active_ruleset, 
          ruleset.round_limit, 
          ruleset.gamemode.value, 
          ruleset.allow_aliases, 
          ruleset.quotes_channel, 
          ruleset.scrape_from, 
          ruleset.scrape_to
        ))
      # Update Database
      await db.execute("DELETE FROM rulesets WHERE guild_id = %s;", (self.guild.id,), commit=False)
      await db.execute_many("""INSERT INTO rulesets 
      (guild_id, ruleset_name, is_active, round_limit, game_type, strict_names, channel_id, scrape_from, scrape_to) 
      VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);""", ruleset_vals)
      await db.disconnect()
  # End of __sync_settings()

  async def __sync(self) -> None:
    """Periodically updates the database with the changes made to the cached objects.
    """
    while True:
      await asyncio.sleep(SYNC_TIMER)
      await self.__sync_players()
      await self.__sync_settings()
  # End of __sync()

  def __get_manager_lock(self) -> asyncio.Lock:
    if self.__manager_lock is None:
      self.__manager_lock = asyncio.Lock()
    return self.__manager_lock
  # End of __get_manager_lock()
# End of Client