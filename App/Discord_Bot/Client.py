## IMPORTS ##
import shlex
import asyncio
from discord.abc import MessageableChannel
from discord.message import Message
from discord.channel import TextChannel
from time import time

from App.Command_Manager.Help_Registry import HELP_REGISTER, _help
from App.Command_Manager.Player_Registry import PLAYER_REGISTER
from App.Command_Manager.Settings_Registry import SETTINGS_REGISTER
from App.Command_Manager.State_Registry import STATE_REGISTER
from App.Database import Database
from App.Discord_Bot import SYNC_TIMER
from App.Discord_Bot.Scraper import Scraper
from App.Game_Manager.SettingsManager import GameType, Ruleset, SettingsManager
from App.Helpers.Response import *
from App.Game_Manager.PlayerManager import PlayerManager
from App.Game_Manager.StateManager import StateManager


## CLASSES ##
class Client():
  """Handles communication for a specific guild/Discord server.
  """
  ## VALUES ##
  ID:int                          # The ID of the guild that is being communicated with.
  players:PlayerManager | None    # The object that handles the players for this guild.
  settings:SettingsManager | None # The object that handles the settings for this guild.
  state:StateManager | None       # The object that handles the game state for this guild.
  scraper:Scraper                 # The object that can scrape this guild.
  lastActivity:float              # The last time the guild was communicated with. 
  __playersSynced:bool            # Whether or not the PlayerManager has already been synchronised during the loop.
  __settingsSynced:bool           # Whether or not the SettingsManager has already been synchronised during the loop.

  
  ## CONSTRUCTOR ##
  def __init__(self, id:int):
    """Creates a Client Object.
    Args:
      id (int): The ID of the guild that is being communicated with.
    """
    self.ID = id
    self.lastActivity = time()
    clientSync = asyncio.create_task(self.__sync(), name=f"clientSync_{self.ID}")
    asyncio._register_task(clientSync)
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
      asyncio.ensure_future(self.sendMessage(message.channel, _help([])))
      return
    self.lastActivity = time()
    tokens[0] = tokens[0].lower()

    if (handler := HELP_REGISTER.get(tokens[0])) != None:
      res = handler(tokens[1:])
    elif (handler := PLAYER_REGISTER.get(tokens[0])) != None:
      if(self.state == None):
        res = handler(await self.__getPlayers(), tokens[1:])
      else:
        res = Response(Status.FORBIDDEN, "Player details cannot be modified during a game. Use /end to end the current session and modify players.")
    elif (handler := SETTINGS_REGISTER.get(tokens[0])) != None:
      if(self.state == None):
        res = handler(await self.__getSettings(), tokens[1:])
      else:
        res = Response(Status.FORBIDDEN, "Settings cannot be modified during a game. Use /end to end the current session and modify settings.")
    elif (handler := STATE_REGISTER.get(tokens[0])) != None:
      res = handler(await self.__getState())
      if tokens[0] == "/end" and res.status == 200:
        self.deloadState()
    else:
      res = Response(Status.BAD_REQUEST, f"Unknown command \"{tokens[0]}\". Use /help for a list of commands.")
      
    if isinstance(res, list):
      for r in res:
        asyncio.ensure_future(self.sendMessage(message.channel, r))
    else:
      asyncio.ensure_future(self.sendMessage(message.channel, res)) # TODO: Fix Pylance
  # End of on_message()

  async def sendMessage(self, channel:MessageableChannel, message:Response) -> None:
    """Sends a message to the discord guid associated with this client. 
    Args:
      channel (TextChannel): The channel to send the message to.
      message (Response): The message to send to the channel.
    """
    asyncio.ensure_future(channel.send(message.message))
  # End of sendMessage()

  async def deloadPlayers(self) -> None:
    """Saves the cached PlayerManager to the Database and removes it from memory.
    """
    if self.players == None:
      return
    await self.__syncPlayers()
    self.players = None
  # End of __deloadPlayers()

  async def deloadSettings(self) -> None:
    """Saves the cached SettingsManager to the Database and removes it from memory.
    """
    if self.settings == None:
      return
    await self.__syncSettings()
    self.settings = None
  # End of __deloadSettings()

  def deloadState(self) -> None:
    self.state = None
  # End of __deloadState()

  ## PRIVATE METHODS ##
  async def __getPlayers(self) -> PlayerManager:
    """Returns the current PlayerManager for this Client. 
    If the PlayerManager is not cached, it will load it from the database and cache it.
    If there is no PlayerManager in the database, it will create a new one and cache it.
    Returns:
      PlayerManager: The current PlayerManager for this client.
    """
    if self.players != None:
      return self.players
    allPlayers:dict[str,set[str]] = {}
    activePlayers = set()
    for name, is_active, alias in await Database.fetchAll(
    """SELECT p.player_name, p.is_active, a.alias_name 
    FROM players AS p LEFT JOIN aliases AS a 
    ON a.guild_id = p.guild_id AND a.player_name = p.player_name 
    WHERE p.guild_id = %s""", (self.ID,)):
      if name not in allPlayers:
        allPlayers[name] = {name}
      allPlayers[name].add(alias)
      if is_active:
        activePlayers.add(name)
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
    if self.settings != None:
      return self.settings
    rulesets:dict[str,Ruleset] = {}
    activeRuleset = "Default"
    for name, isActive, roundLimit, gameType, allowAliases, quotesChannel, scrapeFrom, scrapeTo in await Database.fetchAll(
    "SELECT * FROM rulesets WHERE guild_id = %s", (self.ID,)):
      rulesets[name] = Ruleset(quotesChannel, name, roundLimit, GameType(gameType), allowAliases, scrapeFrom, scrapeTo)
      if isActive:
        activeRuleset = name
    self.settings = SettingsManager(rulesets, activeRuleset)
    return self.settings
  # End of __getSettings()

  async def __getState(self) -> StateManager:
    """Returns the current StateManager for this Client.
    Un-caches the current PlayerManager and SettingsManager, as they cannot be accessed during gameplay.
    Returns:
      StateManager: The current StateManager for this Client.
    """
    if self.state != None:
      return self.state
    self.state = StateManager(self.ID, (await self.__getSettings()).getActiveRuleset(), (await self.__getPlayers()).getActivePlayers())
    await self.deloadPlayers()
    await self.deloadSettings()
    return self.state
  # End of __getState()

  async def __syncPlayers(self, ) -> None:
    """Updates the database with the changes made to the cache PlayerManager object. 
    """
    if self.players == None:
      return
    playerVals = []
    aliasVals = []
    for name, aliases in self.players.allPlayers.items():
      playerVals.append((self.ID, name, name in self.players.activePlayers))
      for alias in aliases:
        aliasVals.append((self.ID, alias, name))
    await Database.execute("DELETE FROM players WHERE guild_id = %s", (self.ID,), commit=False)
    if playerVals != []:
      await Database.executeMany("""INSERT INTO players 
      (guild_id, player_name, is_active) 
      VALUES (%s, %s, %s);""", playerVals, False)
    if aliasVals != []:
      asyncio.ensure_future(Database.executeMany("""INSERT INTO aliases 
      (guild_id, alias_name, player_name) 
      VALUES (%s, %s, %s);""", aliasVals))
    self.__playersSynced = True
  # End of __syncPlayers()

  async def __syncSettings(self) -> None:
    """Updates the database with the changes made to the cache SettingsManager object. 
    """
    if self.settings == None:
      return
    rulesetVals = []
    for name, ruleset in self.settings.rulesets.items():
      rulesetVals.append((self.ID, name, name==self.settings.activeRuleset, ruleset.roundLimit, ruleset.gameType.value, ruleset.allowAliases, ruleset.quotesChannel, ruleset.scrapeFrom, ruleset.scrapeTo))
    await Database.execute("DELETE FROM rulesets WHERE guild_id = %s;", (self.ID,), commit=False)
    asyncio.ensure_future(Database.executeMany("""INSERT INTO rulesets 
    (guild_id, ruleset_name, is_active, round_limit, game_type, strict_names, channel_id, scrape_from, scrape_to) 
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);""", rulesetVals))
    self.__settingsSynced = True
  # End of __syncSettings()

  async def __sync(self) -> None:
    """Periodically updates the database with the changes made to the cached objects.
    """
    while True:
      await asyncio.sleep(SYNC_TIMER)
      if not self.__playersSynced:
        asyncio.ensure_future(self.__syncPlayers())
      if not self.__settingsSynced:
        asyncio.ensure_future(self.__syncSettings())
      self.__playersSynced = False
      self.__settingsSynced = False
  # End of __sync()
# End of Client