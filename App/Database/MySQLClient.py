## IMPORTS ##
import asyncio
from os import getenv
from typing import Any, List, Sequence
from dotenv import load_dotenv
import mysql.connector.aio as sql
from mysql.connector.aio.abstracts import MySQLCursorAbstract
from mysql.connector.types import MySQLConvertibleType, ParamsSequenceType

from App.Database import *

## CLASSES ##
class MySQLClient:
  """Handles connections and queries between the bot and the client database.
  """
  ## VALUES ##
  __connection: sql.PooledMySQLConnection | sql.MySQLConnectionAbstract | None  # The connection to the DontQuoteMe Database.
  __password:str                                                                # The password to access the DontQuoteMe Database.

  ## CONSTRUCTOR ##
  def __init__(self):
    self.__connection = None
    self.__password = self.__load_password()
  # End of __init__()

  ## PUBLIC METHODS ##
  async def connect(self) -> sql.PooledMySQLConnection | sql.MySQLConnectionAbstract:
    async with asyncio.timeout(DATABASE_TIMEOUT):
      if self.__connection is None or not self.__connection.is_connected():
        self.__connection = await sql.connect(**CONNECTION_DETAILS, passwd=self.__password)
      return self.__connection
  # End of connect() 

  async def disconnect(self, commit:bool=True) -> None:
    if commit:
      await self.commit()
    if self.__connection is not None:
      await self.__connection.close()
      self.__connection = None
  # End of disconnect()

  async def commit(self) -> None:
    if self.__connection is None:
      return
    await self.__connection.commit()
  # End of commit()

  async def fetch_all(self, query:str, params:Sequence[MySQLConvertibleType] | dict[str, MySQLConvertibleType] = (), map_results:bool = False) -> Sequence[tuple[Any, ...]]:
    """Wrapper function for `MySQLCursorAbstract.fetchall()` that handles the full connection and execution cycle for the dontquotemeDB.
    Args:
      query (str): The Operation to be executed - it can be a single or a multi statement.
      params (Sequence[MySQLConvertibleType] | dict[MySQLConvertibleType], optional): The parameters found in the tuple or dictionary params are bound to the variables in the operation. Specify variables using `%s` or `%(name)s` parameter style (that is, using format or pyformat style). Defaults to ().
      map_results (bool, optional): If True, it allows you to know what statement caused what result set. Only relevant when working with multi statements. Defaults to False.
    Raises:
      TimeoutError: Thrown when the database could not respond to a query within the timeout period.
    Returns:
      Sequence[tuple[Any]]: The rows returned by query.
    """
    try:
      async with asyncio.timeout(DATABASE_TIMEOUT):
        conn = await self.connect()
        cursor = await conn.cursor()
        await cursor.execute(query, params, map_results)
        return await cursor.fetchall()
    finally:
      cursor.close()
  # End of fetch_all()
  
  async def fetch_one(self, query:str, params:Sequence[MySQLConvertibleType] | dict[str, MySQLConvertibleType] = (), map_results:bool = False) -> tuple[Any, ...] | dict[str, Any] | None:
    """Wrapper function for `MySQLCursorAbstract.fetchone()` that handles the full connection and execution cycle for the dontquotemeDB.
    Args:
      query (str): The Operation to be executed - it can be a single or a multi statement.
      params (Sequence[MySQLConvertibleType] | dict[MySQLConvertibleType], optional): The parameters found in the tuple or dictionary params are bound to the variables in the operation. Specify variables using `%s` or `%(name)s` parameter style (that is, using format or pyformat style). Defaults to ().
      map_results (bool, optional): If True, it allows you to know what statement caused what result set. Only relevant when working with multi statements. Defaults to False.
    Raises:
      TimeoutError: Thrown when the database could not respond to a query within the timeout period.
    Returns:
      tuple[Any]: The row returned by query.
    """
    try:
      async with asyncio.timeout(DATABASE_TIMEOUT):
        conn = await self.connect()
        cursor = await conn.cursor()
        await cursor.execute(query, params, map_results)
        return await cursor.fetchone()
    finally:
      cursor.close()
  # End of fetch_one()

  async def fetch_many(self, query:str, params:Sequence[MySQLConvertibleType] | dict[str, MySQLConvertibleType] = (), map_results:bool = False, size:int=1) -> List[Sequence[Any]]:
    """Wrapper function for `MySQLCursorAbstract.fetchmany()` that handles the full connection and execution cycle for the dontquotemeDB.
    Args:
      query (str): The Operation to be executed - it can be a single or a multi statement.
      params (Sequence[MySQLConvertibleType] | dict[MySQLConvertibleType], optional): The parameters found in the tuple or dictionary params are bound to the variables in the operation. Specify variables using `%s` or `%(name)s` parameter style (that is, using format or pyformat style). Defaults to ().
      map_results (bool, optional): If True, it allows you to know what statement caused what result set. Only relevant when working with multi statements. Defaults to False.
    Raises:
      TimeoutError: Thrown when the database could not respond to a query within the timeout period.
    Returns:
      Sequence[tuple[Any]]: The rows returned by query.
    """
    try:
      async with asyncio.timeout(DATABASE_TIMEOUT):
        conn = await self.connect()
        cursor = await conn.cursor()
        await cursor.execute(query, params, map_results)
        return await cursor.fetchmany(size)
    finally:
      cursor.close()
  # End of fetch_many()

  
  async def execute(self, query:str, params:Sequence[MySQLConvertibleType]|dict[str, MySQLConvertibleType]=(), map_results:bool=False, commit:bool=True) -> int:
    """Wrapper function for `MySQLCursorAbstract.execute()` and `(PooledMySQLConnection | MySQLConnectionAbstract).commit()` that handles the full connection and execution cycle for the dontquotemeDB.
    Args:
      query (str): The Operation to be executed - it can be a single or a multi statement.
      params (Sequence[MySQLConvertibleType] | dict[MySQLConvertibleType], optional): The parameters found in the tuple or dictionary params are bound to the variables in the operation. Specify variables using `%s` or `%(name)s` parameter style (that is, using format or pyformat style). Defaults to ().
      map_results (bool, optional): If True, it allows you to know what statement caused what result set. Only relevant when working with multi statements. Defaults to False.
      commit (bool): Whether or not to commit the changes. If False, the changes will be staged but not executed. Defaults to True.
    Raises:
      TimeoutError: Thrown when the database could not respond to a query within the timeout period.
    Returns:
      int: The number of rows affected by the query.
    """
    try:
      async with asyncio.timeout(DATABASE_TIMEOUT):
        conn = await self.connect()
        cursor = await conn.cursor()
        await cursor.execute(query, params, map_results)
        if commit:
          await conn.commit()
        return cursor.rowcount
    finally:
      cursor.close()
  # End of execute()
  
  async def execute_many(self, query:str, params:Sequence[ParamsSequenceType], commit:bool=True) -> int:
    """Wrapper function for `MySQLCursorAbstract.executemany()` and `(PooledMySQLConnection | MySQLConnectionAbstract).commit()` that handles the full connection and execution cycle for the dontquotemeDB.
    Args:
      query: Operation to be executed.
      params: Parameters to be used when executing the operation.
      commit (bool): Whether or not to commit the changes. If False, the changes will be staged but not executed. Defaults to True.
    Raises:
      TimeoutError: Thrown when the database could not respond to a query within the timeout period.  
    Returns:
      int: The number of rows affected by the query.
    """
    try:
      async with asyncio.timeout(DATABASE_TIMEOUT):
        conn = await self.connect()
        cursor = await conn.cursor()
        await cursor.executemany(query, params)
        if commit:
          await conn.commit()
        return cursor.rowcount
    finally:
      cursor.close()
  # End of execute_many()

  ## PRIVATE METHODS ##
  def __load_password(self) -> str:
    """Loads the database's password from the environment file.
    Raises:
      NameError: Raised when the Environment Variable cannot be found.
      FileNotFoundError: Raised when the Environment File cannot be found.
    Returns:
      str: The database's password.
    """
    load_dotenv()
    password = getenv("DB_PASSWORD")
    if password is None:
      raise NameError("DB_PASSWORD not found in .env file.")
    return password
  # End of __load_password()
# End of Connection