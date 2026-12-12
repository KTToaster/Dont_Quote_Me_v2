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
  quoteChannel:TextChannel    # The channel to scrape quotes from.
  settings:Ruleset            # The ruleset to adhere by when scraping.
  players:dict[str,set[str]]  # The player names to scrape from.
  foundPlayers:dict[str,int]  # The players who have quotes associated with them, and the number of quotes associated with them.
  __lock:asyncio.Lock | None  # The lock that ensures the scraper is not modified concurrently.
  
  ## CONSTRUCTOR ##
  def __init__(self, guild:Guild, settings:Ruleset, players:dict[str,set[str]]):
    self.guild = guild
    self.foundPlayers = {}
    if settings.quotesChannel == None:
      raise AttributeError("Quotes Channel cannot be None.")
    self.settings = settings
    self.players = players
    _qc = self.guild.get_channel(settings.quotesChannel)
    if _qc is not TextChannel:
      raise TypeError("The given Quotes Channel is not a valid Text Channel.")
    settings.quotesChannel = _qc
  # End of __init__()

  ## ACCESSORS ##
  def getLock(self) -> asyncio.Lock:
    """Retrieves the lock for this Scraper Object.
    Returns:
      asyncio.Lock: The lock that ensures the Scraper Object is not modified concurrently. 
    """
    if self.__lock is None:
      self.__lock = asyncio.Lock()
    return self.__lock
  # End of getLock()

  ## PUBLIC METHODS ##
  async def scrapeQuotes(self, force:bool=True) -> None:
    """Collects all the valid quotes in a channel and stores them in a local SQLite database.
    Args:
      force (bool, optional): Whether or not to overwrite the quotes in the current SQLite database,
      if they already exist. Defaults to True. 
    """
    db = SQLiteClient()

    # Check if the Database has quotes belonging to this client.
    exists = (await db.fetchOne(
      "SELECT message_id FROM quotes_table " \
      "WHERE guild_id = %s", 
      (self.guild.id,)
    ) is not None)

    if exists:
      if not force:
        return
      self.clearQuotes(db)
      
    
    async with self.getLock(): 
      history = self.quoteChannel.history(
        limit=None, 
        after=dt.fromtimestamp(self.settings.scrapeFrom), 
        before=dt.fromtimestamp(self.settings.scrapeTo)
      )

      async for message in history:
        # Only pay attention to messages written by users.
        if message.author.bot or message.is_system():
          continue
        
        # Check quote is in the valid format
        quote = Quote.fromMessage(message)
        if quote is None:
          continue

        # Convert alias to name.
        q = PlayerManager.getPlayerFromAlias(self.players, quote.quoted, not self.settings.allowAliases)
        if q is None:
          continue
        quote.quoted = q

        # Add quote to list of quoted players.
        if quote.quoted not in self.foundPlayers:
          self.foundPlayers[quote.quoted] = 0
        self.foundPlayers[quote.quoted] += 1
        
        # Add quote to DB
        db.execute("INSERT INTO quotes_table " \
          "VALUES (%s, %s, %s, %s, %s, %s) " \
          "WHERE message_id and ",
          (self.guild.id, ) + quote.toTuple(),
          False
        )
      db.disconnect()
      await self.cleanUp()
  # End of scrapeQuotes()

  async def popQuote(self) -> Quote | None:
    """Fetches a quote from the SQLite database and removes it.
    Returns:
      Quote: Quote returned from the database
      Response: A response code indicating an error, with a message that can be returned to the user.
    """ 
    async with self.getLock():
      player = random.choice(tuple(self.foundPlayers.keys()))
      
      db = SQLiteClient()
      message_id, quote, quoted, sent, context = await db.fetchOne(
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

      self.foundPlayers[player] -= 1
      if self.foundPlayers[player] <= 0:
        self.foundPlayers.pop(player)

      return Quote(message_id, quote, quoted, sent, context)
  # End of getQuote()

  async def cleanUp(self) -> None:
    async with self.getLock():
      del self.players
      del self.settings
  # End of cleanUp()

  def clearQuotes(self, db:SQLiteClient|None=None) -> None:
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
  # End of clearQuotes()
# End of Scraper