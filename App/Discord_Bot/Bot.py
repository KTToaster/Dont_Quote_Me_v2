## IMPORTS ##
import asyncio
import discord
from os import getenv
from time import time
from typing import Any, Sequence, overload
from discord.message import Message
from dotenv import load_dotenv

from App.Database.MySQLClient import MySQLClient
from App.Discord_Bot import *
from App.Discord_Bot.Client import Client
from App.Helpers import stringifyArray

## CLASSES ##
class Bot(discord.Client):
  """The Discord Bot that interacts with the API.
  """
  ## VALUES ##
  API_KEY:str                           # The API Key associated with the Discord self.
  clientCache:dict[int, Client]         # The clients that are currently active.
  __cacheLoop:asyncio.Task[None] | None # The Task that the checkCache() function runs in.
  __cacheLock:asyncio.Lock | None       # The Lock that ensures the clientCache is not modified concurrently.

  ## CONSTRUCTOR ##
  def __init__(self):
    self.__loadAPIKey()
    self.clientCache = {}
    self.__cacheLoop = None
    self.__cacheLock = None

    super().__init__(intents=discord.Intents.default())
  # End of __init__()

  ## ACCESSORS ##
  def getCacheLock(self) -> asyncio.Lock:
    """Retrieves the lock that ensures the cache is not modified concurrently.
    Returns:
      asyncio.Lock: The lock that ensures the cache is not modified concurrently.
    """
    if self.__cacheLock is None:
      self.__cacheLock = asyncio.Lock()
    return self.__cacheLock
  # End of __getCacheLock()

  ## PARENT METHODS ##
  async def setup_hook(self) -> None:
    if self.__cacheLoop is None or self.__cacheLoop.done():
      self.__cacheLoop = asyncio.create_task(self.__checkCache(), name="cacheLoop")
    return await super().setup_hook()
  # End of setup_hook

  async def close(self) -> None:
    """Stops the `__checkCache()` Task and closes the connection with the Discord Bot.
    """
    if self.__cacheLoop is not None:
      self.__cacheLoop.cancel()
      try:
        await self.__cacheLoop
      except asyncio.CancelledError:
        pass
      self.__cacheLoop = None
    await super().close()
  # End of closeConnection()

  async def on_ready(self) -> None:
    """Initialisation steps to make when the Bot connects to the Discord API.
    """
    print("Don't Quote Me Bot Online.\nKnown Clients: ")
    print(stringifyArray(await self.listClients()))
  # End of on_ready() 

  async def on_message(self, message:Message) -> None:
    """Receives a message from a discord server and delegates it to the appropriate client object.
    Args:
      message (Message): the message received from the discord server.
    """
    # Ignore own messages
    if self.user is not None and message.author.id == self.user.id:
      return
    
    print("Received Message:", " "*4, message) 
    # Ignore anything before command word (!DQM)
    commandIndex:int
    try:
      commandIndex = message.content.upper().index("!DQM") 
    except ValueError:
      return
    if commandIndex != 0 and message.content[commandIndex-1] == '\\': # Ignore Escaped Command Words
      return
    message.content = message.content[commandIndex:]

    # Delegate to client
    if message.guild is None:
      raise Exception("Guild could not be retrieved.")

    await (await self.cacheClient(message.guild.id)).on_message(message)
  # End of on_message() 

  ## PUBLIC METHODS ##
  async def storeClient(self, clientID:int) -> None:
    """Stores a client in the game's database.
    Args:
      clientID (int): The ID of the client to store in the game's database. Should be the same as the guild ID provided by discord.
    """
    db = MySQLClient()
    await db.execute("INSERT INTO clients (guild_id, last_activity) VALUES (%s, %s)", (clientID, time()))
    await db.disconnect()
  # End of storeClient()

  async def deleteClient(self, clientID:int) -> None:
    """Deletes a client currently stored in the game's database.
    Removes all reference of the client, including any objects that use it as a partial key.
    If the client is currently cached, it will also remove the client from the cache.
    Args:
      clientID (int): The ID of the client to remove from the game's database. Should be the same as the guild ID provided by discord.
    """
    db = MySQLClient()
    await db.execute("DELETE FROM clients WHERE guild_id = %s;", (clientID,))
    await db.disconnect()
    async with self.getCacheLock():    
      self.clientCache.pop(clientID, None) # Remove from cache as well
  # End of deleteClient()
  
  async def cacheClient(self, clientID:int) -> Client:
    """Moves a client from the game's database into the cache.
    If the client is already in the cache, it resets it's timer.
    If the client does not exist, it creates it.
    Args:
      clientID (int): The ID of the client to cache. Should be the same as the guild ID provided by discord.
    """
    async with self.getCacheLock():
      if clientID not in self.clientCache: # Check cache first to prevent wasted messages to the DB.
        if clientID in await self.listClients():
          self.clientCache[clientID] = Client(self.get_guild(clientID))
        else:
          await self.storeClient(clientID)
          self.clientCache[clientID] = Client(self.get_guild(clientID))
      self.clientCache[clientID].lastActivity = time()
      return self.clientCache[clientID]
  # End of cacheClient()

  async def uncacheClient(self, clientID:int) -> None:
    """Removes a client from the game's cache, but leaves it in the game's database.
    Args:
      clientID (int): The ID of the client to uncache. Should be the same as the guild ID provided by discord.
    """
    async with self.getCacheLock():
      await self.clientCache[clientID].deloadState()
      await self.clientCache[clientID].deloadSettings()
      await self.clientCache[clientID].deloadPlayers()
      db = MySQLClient()
      await db.execute("UPDATE clients SET last_activity = %s WHERE guild_id = %s", (self.clientCache[clientID].lastActivity, clientID))
      await db.disconnect()
      self.clientCache.pop(clientID)
  # End of uncacheClient()

  async def getEvictionCandidates(self) -> list[Client]:
    """Returns the oldest objects in the cache until there is enough space to add a new client.
    The oldest objects are not deleted by this function, and should be removed by the calling function as necessary.
    Removes any objects past their timeout, prior to finding the list of eviction candidates.
    Returns:
      list[Client]: The list of the oldest objects in the cache. 
    """
    # Remove anything timed out.
    timedOut:list[int] = []
    for id, client in self.clientCache.items():
      if time() - client.lastActivity > CACHE_TIMEOUT:
        timedOut.append(id) # Store timed out and delete after the dict has been iterated through - prevents RunTimeErrors.
    for id in timedOut:
      await self.uncacheClient(id)

    # Find eviction candidates.
    toEvict = len(self.clientCache) - (CACHE_LENGTH - 1)
    if toEvict <= 0: # Check if eviction is needed.
      return []
    evictionCandidates = sorted(self.clientCache.values(), key=lambda client: client.lastActivity)
      
    return evictionCandidates[:toEvict]
  # End of getEvictionCandidates()

  async def listClients(self) -> list[int]:
    """Lists the IDs of all the clients in the database.
    Returns:
      list[int]: All the IDs of the clients in the database
    """
    db = MySQLClient()
    try:
      return [id[0] for id in await db.fetchAll("SELECT guild_id FROM clients")]
    finally:
      await db.disconnect()
  # End of listClients()

  ## PRIVATE METHODS ##
  def __loadAPIKey(self) -> None:
    """Loads the Bot's API key from the .env file. 
    """
    if load_dotenv():
      API_KEY = getenv("DISCORD_API_KEY")
      if API_KEY is None:
        raise NameError("DISCORD_API_KEY not found in .env file.")
      self.API_KEY = API_KEY
      return
    raise FileNotFoundError("Could not find .env file.")
  # End of loadAPIKey()

  async def __checkCache(self) -> None:
    """Periodically checks the cache for overflows and timed-out Clients.
    """
    while True:
      await asyncio.sleep(CACHE_TIMER)
      overflow = (await self.getEvictionCandidates())[:-1]
      for client in overflow:
        try:
          await self.uncacheClient(client.guild.id)
        except:
          print(f"Error uncaching Client: {client.guild.id}.")
  # End of __checkCache()
# End of Bot