## IMPORTS ##
import asyncio
from os import getenv
from typing import Any, List, Sequence
from dotenv import load_dotenv
import mysql.connector.aio as sql
from mysql.connector.types import MySQLConvertibleType, ParamsSequenceType

## CONSTANTS ##
HOST = "127.0.0.1"  # Local for testing
USER = "root"
PORT = 3306
DATABASE = "dontquotemeDB"
DATABASE_TIMEOUT = 5.0

CONNECTION_DETAILS = {
  "user":USER,
  "host": HOST,
  "port": PORT,
  "database":DATABASE
}

## CLASSES ##
class Database:
  @staticmethod
  async def fetchAll(query:str, params:Sequence[MySQLConvertibleType] | dict[str, MySQLConvertibleType] = (), map_results:bool = False) -> Sequence[tuple[Any, ...]]:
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
    async with asyncio.timeout(DATABASE_TIMEOUT):
      conn = await sql.connect(**CONNECTION_DETAILS, passwd=Database.__loadPassword())
      try:
        cursor = await conn.cursor()
        try:
          await cursor.execute(query, params, map_results)
          return await cursor.fetchall()
        finally:
          await cursor.close()
      finally:
        await conn.close()
  # End of fetchAll()

  @staticmethod
  async def fetchOne(query:str, params:Sequence[MySQLConvertibleType] | dict[str, MySQLConvertibleType] = (), map_results:bool = False) -> tuple[Any, ...] | dict[str, Any] | None:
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
    async with asyncio.timeout(DATABASE_TIMEOUT):
      conn = await sql.connect(**CONNECTION_DETAILS, passwd=Database.__loadPassword())
      try:
        cursor = await conn.cursor()
        try:
          await cursor.execute(query, params, map_results)
          return await cursor.fetchone()
        finally:
          await cursor.close()
      finally:
        await conn.close()
  # End of fetchOne()

  @staticmethod
  async def fetchMany(query:str, params:Sequence[MySQLConvertibleType] | dict[str, MySQLConvertibleType] = (), map_results:bool = False, size:int=1) -> List[Sequence[Any]]:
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
    async with asyncio.timeout(DATABASE_TIMEOUT):
      conn = await sql.connect(**CONNECTION_DETAILS, passwd=Database.__loadPassword())
      try:
        cursor = await conn.cursor()
        try:
          await cursor.execute(query, params, map_results)
          return await cursor.fetchmany(size)
        finally:
          await cursor.close()
      finally:
        await conn.close()
  # End of fetchMany()

  @staticmethod
  async def execute(query:str, params:Sequence[MySQLConvertibleType]|dict[str, MySQLConvertibleType]=(), map_results:bool=False, commit:bool=True) -> int:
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
    async with asyncio.timeout(DATABASE_TIMEOUT):
      conn = await sql.connect(**CONNECTION_DETAILS, passwd=Database.__loadPassword())
      try:
        cursor = await conn.cursor()
        try:
          await cursor.execute(query, params, map_results)
          if(commit):
            await conn.commit()
          return cursor.rowcount
        finally:
          await cursor.close()
      finally:
        await conn.close()
  # End of execute()

  @staticmethod
  async def executeMany(query:str, params:Sequence[ParamsSequenceType], commit:bool=True) -> int:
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
    async with asyncio.timeout(DATABASE_TIMEOUT):
      conn = await sql.connect(**CONNECTION_DETAILS, passwd=Database.__loadPassword())
      try:
        cursor = await conn.cursor()
        try:
          await cursor.executemany(query, params)
          if(commit):
            await conn.commit()
          return cursor.rowcount
        finally:
          await cursor.close()
      finally:
        await conn.close()
  # End of execute()

  ## PRIVATE METHODS ##
  @staticmethod
  def __loadPassword() -> str:
    """Loads the database's password from the environment file.
    Raises:
      NameError: Raised when the Environment Variable cannot be found.
      FileNotFoundError: Raised when the Environment File cannot be found.
    Returns:
      str: The database's password.
    """
    if load_dotenv():
      password = getenv("DB_PASSWORD")
      if password == None:
        raise NameError("DB_PASSWORD not found in .env file.")
      return password
    raise FileNotFoundError("Could not find .env file.")
  # End of __loadPassword()
# End of Database