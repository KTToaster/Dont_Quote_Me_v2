## IMPORTS ##
import asyncio
import random
import re
from datetime import datetime as dt
from discord import Guild, TextChannel

from App.Database.SQLiteClient import SQLiteClient
from App.Game_Manager.PlayerManager import PlayerManager
from App.Game_Manager.SettingsManager import Ruleset
from App.Helpers.Quote import Quote

## CLASSES ##
class Scraper():
  """Handles scraping Discord channels for Quotes. 
  """
  ## VALUES ##
  guild:Guild                 # The guild to scrape quotes from.
  quote_channel:TextChannel    # The channel to scrape quotes from.
  settings:Ruleset            # The ruleset to adhere by when scraping.
  players:dict[str,set[str]]  # The player names to scrape from.
  found_players:dict[str,int]  # The players who have quotes associated with them, and the number of quotes associated with them.
  __lock:asyncio.Lock | None  # The lock that ensures the scraper is not modified concurrently.
  
  ## CONSTRUCTOR ##
  def __init__(self, guild:Guild, settings:Ruleset, players:dict[str,set[str]]):
    self.guild = guild
    self.found_players = {}
    if settings.quotes_channel == None:
      raise AttributeError("Quotes Channel cannot be None.")
    self.settings = settings
    self.players = players
    _qc = self.guild.get_channel(settings.quotes_channel)
    if _qc is not TextChannel:
      raise TypeError("The given Quotes Channel is not a valid Text Channel.")
    settings.quotes_channel = _qc
    
    asyncio.run(self.scrape_quotes())
  # End of __init__()

  ## ACCESSORS ##
  def get_lock(self) -> asyncio.Lock:
    """Retrieves the lock for this Scraper Object.
    Returns:
      asyncio.Lock: The lock that ensures the Scraper Object is not modified concurrently. 
    """
    if self.__lock is None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of get_lock()

  ## PUBLIC METHODS ##
  async def scrape_quotes(self, force:bool=True) -> None:
    """Collects all the valid quotes in a channel and stores them in a local SQLite database.
    Args:
      force (bool, optional): Whether or not to overwrite the quotes in the current SQLite database,
      if they already exist. Defaults to True. 
    """
    db = SQLiteClient()

    # Check if the Database has quotes belonging to this client.
    exists = (await db.fetch_one(
      "SELECT message_id FROM quotes_table " \
      "WHERE guild_id = %s", 
      (self.guild.id,)
    ) is not None)

    if exists:
      if not force:
        return
      self.clear_quotes(db)
      
    async with self.get_lock(): 
      history = self.quote_channel.history(
        limit=None, 
        after=dt.fromtimestamp(self.settings.scrape_from), 
        before=dt.fromtimestamp(self.settings.scrape_to)
      )

      async for message in history:
        # Only pay attention to messages written by users.
        if message.author.bot or message.is_system():
          continue
        
        # Check quote is in the valid format
        quote = Quote.from_message(message)
        if quote is None:
          continue

        # Convert alias to name.
        q = PlayerManager.get_player_by_alias(self.players, quote.quoted, not self.settings.allow_aliases)
        if q is None:
          continue
        quote.quoted = q

        # Add quote to list of quoted players.
        if quote.quoted not in self.found_players:
          self.found_players[quote.quoted] = 0
        self.found_players[quote.quoted] += 1
        
        # Add quote to DB
        db.execute("INSERT INTO quotes_table " \
          "VALUES (%s, %s, %s, %s, %s, %s) " \
          "WHERE message_id and ",
          (self.guild.id, ) + quote.to_tuple(),
          False
        )
      db.disconnect()
      await self.clean_up()
  # End of scrape_quotes()

  async def pop_quote(self) -> Quote | None:
    """Fetches a quote from the SQLite database and removes it.
    Returns:
      Quote: Quote returned from the database
      Response: A response code indicating an error, with a message that can be returned to the user.
    """ 
    async with self.get_lock():
      player = random.choice(tuple(self.found_players.keys()))
      
      db = SQLiteClient()
      message_id, quote, quoted, sent, context = await db.fetch_one(
        "SELECT TOP 1 FROM quotes_table " \
        "WHERE guild_id, quoted = (%s, %s) " \
        "ORDER BY NEWID()", 
        (self.guild.id, player)
      )
      db.execute(
        "DELETE FROM quotes_table " \
        "WHERE guild_id, message_id = (%s, %s)",
        (self.guild.id, message_id)
      )
      db.disconnect()

      self.found_players[player] -= 1
      if self.found_players[player] <= 0:
        self.found_players.pop(player)

      return Quote(message_id, quote, quoted, sent, context)
  # End of getQuote()

  async def clean_up(self) -> None:
    async with self.get_lock():
      del self.players
      del self.settings
  # End of clean_up()

  def clear_quotes(self, db:SQLiteClient|None=None) -> None:
    """Removes all the remaining quotes in the SQL database.
    Returns:
      Response: Whether or not the operation was successful, and a message that can be returned to the user.
    """
    if db is not None:
      _db = db
    else:
      _db = SQLiteClient()
    _db.execute("DELETE FROM quotes_table " \
      "WHERE guild_id = %s", 
      (self.guild.id,), False
    )
    # Only handle commitment and disconnection if it's a new instance of SQLiteClient.
    if db is None:
      _db.disconnect(commit=True)  
  # End of clear_quotes()
# End of Scraper