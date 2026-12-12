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
  lastActivity:float                    # The last time the guild was communicated with.
  __syncTask:asyncio.Task[None] | None  # The task that the __sync() function runs in.
  __playersSynced:bool                  # Whether or not the PlayerManager has already been synchronised during the loop.
  __settingsSynced:bool                 # Whether or not the SettingsManager has already been synchronised during the loop.
  __managerLock:asyncio.Lock | None     # The lock that ensures the GameManagers are not modified concurrently. 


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
    self.lastActivity = time()
    self.__syncTask = None
    self.__playersSynced = True
    self.__settingsSynced = True
    
    if self.__syncTask is None or self.__syncTask.done():
      self.__syncTask = asyncio.create_task(self.__sync(), name=f"sync_{self.guild.id}")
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
      await self.sendMessage(message.channel, _help([]))
      return
    tokens[0] = tokens[0].lower()

    if (handler := HELP_REGISTER.get(tokens[0])) is not None:
      res = handler(tokens[1:])
    elif (handler := PLAYER_REGISTER.get(tokens[0])) is not None:
      if(self.state is None):
        res = await handler(await self.__getPlayers(), tokens[1:])
      else:
        res = Response(Status.FORBIDDEN, "Player details cannot be modified during a game. Use /end to end the current session and modify players.")
    elif (handler := SETTINGS_REGISTER.get(tokens[0])) is not None:
      if(self.state is None):
        res = await handler(await self.__getSettings(), tokens[1:])
      else:
        res = Response(Status.FORBIDDEN, "Settings cannot be modified during a game. Use /end to end the current session and modify settings.")
    elif (handler := STATE_REGISTER.get(tokens[0])) is not None:
      res = await handler(await self.__getState())
      if tokens[0] == "/end" and res.status == 200:
        await self.deloadState()
    else:
      res = Response(Status.BAD_REQUEST, f"Unknown command \"{tokens[0]}\". Use /help for a list of commands.")
        
    if isinstance(res, list):
      for r in res:
        await self.sendMessage(message.channel, r)
    else:
      await self.sendMessage(message.channel, res)
  # End of on_message()

  async def sendMessage(self, channel:MessageableChannel, message:Response) -> None:
    """Sends a message to the discord guid associated with this client. 
    Args:
      channel (TextChannel): The channel to send the message to.
      message (Response): The message to send to the channel.
    """
    await channel.send(message.message)
  # End of sendMessage()

  async def deloadPlayers(self) -> None:
    """Saves the cached PlayerManager to the Database and removes it from memory.
    """
    async with self.__getManagerLock():
      if self.players is None:
        return
      await self.__syncPlayers()
      self.players = None
  # End of __deloadPlayers()

  async def deloadSettings(self) -> None:
    """Saves the cached SettingsManager to the Database and removes it from memory.
    """
    async with self.__getManagerLock():
      if self.settings is None:
        return
      await self.__syncSettings()
      self.settings = None
  # End of __deloadSettings()

  async def deloadState(self) -> None:
    """Removes the cached StateManager from memory.
    """
    async with self.__getManagerLock():
      self.state = None
  # End of __deloadState()

  async def stopSync(self) -> None:
    """Stops the `__sync()` Task for this Client.
    """
    if self.__syncTask is None:
      return
    self.__syncTask.cancel()
    try:
      await self.__syncTask
    except asyncio.CancelledError:
      pass
    self.__syncTask = None
  # End of stopSync()

  ## PRIVATE METHODS ##
  async def __getPlayers(self) -> PlayerManager:
    """Returns the current PlayerManager for this Client. 
    If the PlayerManager is not cached, it will load it from the database and cache it.
    If there is no PlayerManager in the database, it will create a new one and cache it.
    Returns:
      PlayerManager: The current PlayerManager for this client.
    """
    if self.players is not None:
      return self.players
    allPlayers:dict[str,set[str]] = {}
    activePlayers = set()
    db = MySQLClient()
    for name, is_active, alias in await db.fetchAll(
    """SELECT p.player_name, p.is_active, a.alias_name 
    FROM players AS p LEFT JOIN aliases AS a 
    ON a.guild_id = p.guild_id AND a.player_name = p.player_name 
    WHERE p.guild_id = %s""", (self.guild.id,)):
      if name not in allPlayers:
        allPlayers[name] = {name}
      allPlayers[name].add(alias)
      if is_active:
        activePlayers.add(name)
    await db.disconnect()
    self.players = PlayerManager(allPlayers, activePlayers)
    return self.players
  # End of __getPlayers()

  async def __getSettings(self) -> SettingsManager:
    """Returns the current SettingsManager for this Client. 
    If the SettingsManager is not cached, it will load it from the database and cache it.
    If there is no SettingsManager in the database, it will create a new one and cache it.
    Returns:
      SettingsManager: The current SettingsManager for this client.
    """
    if self.settings is not None:
      return self.settings
    rulesets:dict[str,Ruleset] = {}
    activeRuleset = "Default"
    db = MySQLClient()
    for name, isActive, roundLimit, gameType, allowAliases, quotesChannel, scrapeFrom, scrapeTo in await db.fetchAll(
    "SELECT * FROM rulesets WHERE guild_id = %s", (self.guild.id,)):
      rulesets[name] = Ruleset(quotesChannel, name, roundLimit, GameType(gameType), allowAliases, scrapeFrom, scrapeTo)
      if isActive:
        activeRuleset = name
    await db.disconnect()
    self.settings = SettingsManager(rulesets, activeRuleset)
    return self.settings
  # End of __getSettings()

  async def __getState(self) -> StateManager:
    """Returns the current StateManager for this Client.
    Un-caches the current PlayerManager and SettingsManager, as they cannot be accessed during gameplay.
    Returns:
      StateManager: The current StateManager for this Client.
    """
    if self.state is not None:
      return self.state
    self.state = StateManager(self.guild, await (await self.__getSettings()).getActiveRuleset(), await (await self.__getPlayers()).getActivePlayers())
    await self.deloadPlayers()
    await self.deloadSettings()
    return self.state
  # End of __getState()

  async def __syncPlayers(self) -> None:
    """Updates the database with the changes made to the cache PlayerManager object. 
    """
    if self.players is None:
      return
    # Serialise PlayerManager Object
    playerVals = []
    aliasVals = []
    async with self.players.getLock():
      for name, aliases in self.players.allPlayers.items():
        playerVals.append((self.guild.id, name, name in self.players.activePlayers))
        for alias in aliases:
          aliasVals.append((self.guild.id, alias, name))
      # Update Database
      db = MySQLClient()
      await db.execute("DELETE FROM players WHERE guild_id = %s", (self.guild.id,), commit=False)
      if playerVals != []:
        await db.executeMany("""INSERT INTO players 
        (guild_id, player_name, is_active) 
        VALUES (%s, %s, %s);""", playerVals, False)
      if aliasVals != []:
        await db.executeMany("""INSERT INTO aliases 
        (guild_id, alias_name, player_name) 
        VALUES (%s, %s, %s);""", aliasVals)
      await db.disconnect()
      self.__playersSynced = True
  # End of __syncPlayers()

  async def __syncSettings(self) -> None:
    """Updates the database with the changes made to the cache SettingsManager object. 
    """
    if self.settings is None:
      return
    # Serialise Settings Object
    rulesetVals = []
    async with self.settings.getLock():
      db = MySQLClient()
      for name, ruleset in self.settings.rulesets.items():
        rulesetVals.append((
          self.guild.id, 
          name, 
          name==self.settings.activeRuleset, 
          ruleset.roundLimit, 
          ruleset.gameType.value, 
          ruleset.allowAliases, 
          ruleset.quotesChannel, 
          ruleset.scrapeFrom, 
          ruleset.scrapeTo
        ))
      # Update Database
      await db.execute("DELETE FROM rulesets WHERE guild_id = %s;", (self.guild.id,), commit=False)
      await db.executeMany("""INSERT INTO rulesets 
      (guild_id, ruleset_name, is_active, round_limit, game_type, strict_names, channel_id, scrape_from, scrape_to) 
      VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);""", rulesetVals)
      await db.disconnect()
      self.__settingsSynced = True
  # End of __syncSettings()

  async def __sync(self) -> None:
    """Periodically updates the database with the changes made to the cached objects.
    """
    while True:
      await asyncio.sleep(SYNC_TIMER)
      if not self.__playersSynced:
        await self.__syncPlayers()
      if not self.__settingsSynced:
        await self.__syncSettings()
      self.__playersSynced = False
      self.__settingsSynced = False
  # End of __sync()

  def __getManagerLock(self) -> asyncio.Lock:
    if self.__managerLock is None:
      self.__managerLock = asyncio.Lock()
    return self.__managerLock
  # End of __getManagerLock()
# End of Client