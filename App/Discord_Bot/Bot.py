## IMPORTS ##
import asyncio
import discord
from os import getenv
from time import time
from discord.message import Message
from dotenv import load_dotenv

from App.Database.MySQLClient import MySQLClient
from App.Discord_Bot import *
from App.Discord_Bot.Client import Client
from App.Helpers import stringify_array

## CLASSES ##
class Bot(discord.Client):
  """The Discord Bot that interacts with the API.
  """
  ## VALUES ##
  API_KEY:str                             # The API Key associated with the Discord self.
  client_cache:dict[int, Client]          # The clients that are currently active.
  __cache_loop:asyncio.Task[None] | None  # The Task that the checkCache() function runs in.
  __cache_lock:asyncio.Lock | None        # The Lock that ensures the client_cache is not modified concurrently.

  ## CONSTRUCTOR ##
  def __init__(self):
    self.__load_keys()
    self.client_cache = {}
    self.__cache_loop = None
    self.__cache_lock = None

    super().__init__(intents=discord.Intents.default())
  # End of __init__()

  ## ACCESSORS ##
  def get_cache_lock(self) -> asyncio.Lock:
    """Retrieves the lock that ensures the cache is not modified concurrently.
    Returns:
      asyncio.Lock: The lock that ensures the cache is not modified concurrently.
    """
    if self.__cache_lock is None:
      self.__cache_lock = asyncio.Lock()
    return self.__cache_lock
  # End of __get_cache_lock()

  ## PARENT METHODS ##
  async def setup_hook(self) -> None:
    if self.__cache_loop is None or self.__cache_loop.done():
      self.__cache_loop = asyncio.create_task(self.__check_cache(), name="cache_loop")
    return await super().setup_hook()
  # End of setup_hook

  async def close(self) -> None:
    """Stops the `__check_cache()` Task and closes the connection with the Discord Bot.
    """
    if self.__cache_loop is not None:
      self.__cache_loop.cancel()
      try:
        await self.__cache_loop
      except asyncio.CancelledError:
        pass
      self.__cache_loop = None
    await super().close()
  # End of closeConnection()

  async def on_ready(self) -> None:
    """Initialisation steps to make when the Bot connects to the Discord API.
    """
    print("Don't Quote Me Bot Online.\nKnown Clients: ")
    print(stringify_array(await self.list_clients()))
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
    command_index:int
    try:
      command_index = message.content.upper().index("!DQM") 
    except ValueError:
      return
    if command_index != 0 and message.content[command_index-1] == '\\': # Ignore Escaped Command Words
      return
    message.content = message.content[command_index:]

    # Delegate to client
    if message.guild is None:
      raise Exception("Guild could not be retrieved.")

    await (await self.cache_client(message.guild.id)).on_message(message)
  # End of on_message() 

  ## PUBLIC METHODS ##
  async def store_client(self, client_id:int) -> None:
    """Stores a client in the game's database.
    Args:
      client_id (int): The ID of the client to store in the game's database. Should be the same as the guild ID provided by discord.
    """
    db = MySQLClient()
    await db.execute("INSERT INTO clients (guild_id, last_activity) VALUES (%s, %s)", (client_id, time()))
    await db.disconnect()
  # End of store_client()

  async def delete_client(self, client_id:int) -> None:
    """Deletes a client currently stored in the game's database.
    Removes all reference of the client, including any objects that use it as a partial key.
    If the client is currently cached, it will also remove the client from the cache.
    Args:
      client_id (int): The ID of the client to remove from the game's database. Should be the same as the guild ID provided by discord.
    """
    db = MySQLClient()
    await db.execute("DELETE FROM clients WHERE guild_id = %s;", (client_id,))
    await db.disconnect()
    async with self.get_cache_lock():    
      self.client_cache.pop(client_id, None) # Remove from cache as well
  # End of delete_client()
  
  async def cache_client(self, client_id:int) -> Client:
    """Moves a client from the game's database into the cache.
    If the client is already in the cache, it resets it's timer.
    If the client does not exist, it creates it.
    Args:
      client_id (int): The ID of the client to cache. Should be the same as the guild ID provided by discord.
    """
    async with self.get_cache_lock():
      if client_id not in self.client_cache: # Check cache first to prevent wasted messages to the DB.
        if client_id in await self.list_clients():
          self.client_cache[client_id] = Client(self.get_guild(client_id))
        else:
          await self.store_client(client_id)
          self.client_cache[client_id] = Client(self.get_guild(client_id))
      self.client_cache[client_id].last_activity = time()
      return self.client_cache[client_id]
  # End of cache_client()

  async def uncache_client(self, client_id:int) -> None:
    """Removes a client from the game's cache, but leaves it in the game's database.
    Args:
      client_id (int): The ID of the client to uncache. Should be the same as the guild ID provided by discord.
    """
    async with self.get_cache_lock():
      await self.client_cache[client_id].stop_sync()
      await self.client_cache[client_id].deload_state()
      await self.client_cache[client_id].deload_settings()
      await self.client_cache[client_id].deload_players()
      db = MySQLClient()
      await db.execute("UPDATE clients SET last_activity = %s WHERE guild_id = %s", (self.client_cache[client_id].last_activity, client_id))
      await db.disconnect()
      self.client_cache.pop(client_id)
  # End of uncache_client()

  async def get_eviction_candidates(self) -> list[Client]:
    """Returns the oldest objects in the cache until there is enough space to add a new client.
    The oldest objects are not deleted by this function, and should be removed by the calling function as necessary.
    Removes any objects past their timeout, prior to finding the list of eviction candidates.
    Returns:
      list[Client]: The list of the oldest objects in the cache. 
    """
    # Remove anything timed out.
    timed_out:list[int] = []
    for id, client in self.client_cache.items():
      if time() - client.last_activity > CACHE_TIMEOUT:
        timed_out.append(id) # Store timed out and delete after the dict has been iterated through - prevents RunTimeErrors.
    for id in timed_out:
      await self.uncache_client(id)

    # Find eviction candidates.
    to_evict = len(self.client_cache) - (CACHE_LENGTH - 1)
    if to_evict <= 0: # Check if eviction is needed.
      return []
    evictionCandidates = sorted(self.client_cache.values(), key=lambda client: client.last_activity)
      
    return evictionCandidates[:to_evict]
  # End of get_eviction_candidates()

  async def list_clients(self) -> list[int]:
    """Lists the IDs of all the clients in the database.
    Returns:
      list[int]: All the IDs of the clients in the database
    """
    db = MySQLClient()
    try:
      return [id[0] for id in await db.fetch_all("SELECT guild_id FROM clients")]
    finally:
      await db.disconnect()
  # End of list_clients()

  ## PRIVATE METHODS ##
  def __load_keys(self) -> None:
    """Loads the Bot's API key from the .env file. 
    """
    if load_dotenv():
      API_KEY = getenv("DISCORD_API_KEY")
      if API_KEY is None:
        raise NameError("DISCORD_API_KEY not found in .env file.")
      self.API_KEY = API_KEY
      return
    raise FileNotFoundError("Could not find .env file.")
  # End of __load_keys()

  async def __check_cache(self) -> None:
    """Periodically checks the cache for overflows and timed-out Clients.
    """
    while True:
      await asyncio.sleep(CACHE_TIMER)
      overflow = (await self.get_eviction_candidates())[:-1]
      for client in overflow:
        try:
          await self.uncache_client(client.guild.id)
        except:
          print(f"Error uncaching Client: {client.guild.id}.")
  # End of __check_cache()
# End of Bot