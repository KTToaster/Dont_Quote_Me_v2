## IMPORTS ##
import asyncio
import sqlite3 as sql
from os import getenv
from typing import Any, Iterable
from dotenv import load_dotenv

from App.Database import DATABASE_TIMEOUT

## CLASSES ##
class SQLiteClient():
  """Handles connections and queries between the bot and the quote database.
  """
  ## VALUES ##
  __connection: sql.Connection | None # The connection to the quote Database.
  
  ## CONSTRUCTOR ##
  def __init__(self):
    self.__connection = None
  # End of __init__()

  ## PUBLIC METHODS ##
  def disconnect(self, commit:bool=True) -> None:
    if commit:
      self.commit()
    if self.__connection is not None:
      self.__connection.close()
      self.__connection = None
  # End of disconnect()

  def commit(self) -> None:
    if self.__connection is None:
      return
    self.__connection.commit()
  # End of commit()

  def connect(self) -> sql.Connection:
    if self.__connection is None:
      self.__connection = sql.connect("./App/Database/SQLiteDB/quotedb", timeout=DATABASE_TIMEOUT)
    return self.__connection
  # End of connect()   
  
  def fetch_all(self, sql:str, parameters:sql._Parameters = ()) -> list[Any]:
    try:
      conn = self.connect()
      cursor = conn.cursor()
      cursor.execute(sql, parameters)
      return cursor.fetchall()
    finally:
      cursor.close()
  # End of fetch_all()

  def fetch_one(self, sql:str, parameters:sql._Parameters = ()) -> Any:
    try:
      conn = self.connect()
      cursor = conn.cursor()
      cursor.execute(sql, parameters)
      return cursor.fetchone()
    finally:
      cursor.close()
  # End of fetch_one()

  def fetch_many(self, sql:str, parameters:sql._Parameters = (), size:int=1) -> list[Any]:
    try:
      conn = self.connect()
      cursor = conn.cursor()
      cursor.execute(sql, parameters)
      return cursor.fetchmany(size)
    finally:
      cursor.close()
  # End of fetch_many()

  def execute(self, query:str, parameters:sql._Parameters=(), commit:bool=True) -> int:
    """Wrapper function for `Connection.execute()` and `Cursor.commit()` that handles the full connection and execution cycle for the dontquotemeDB.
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
      conn = self.connect()
      cursor = conn.cursor()
      cursor.execute(query, parameters)
      if commit:
        conn.commit()
      return cursor.rowcount
    finally:
      cursor.close()
  # End of execute()

  def execute_many(self, query:str, parameters:Iterable[sql._Parameters], commit:bool=True) -> int:
    """Wrapper function for `Connection.executemany()` and `Cursor.commit()` that handles the full connection and execution cycle for the dontquotemeDB.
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
        conn = self.connect()
        cursor = conn.cursor()
        cursor.executemany(query, parameters)
        if commit:
          conn.commit()
        return cursor.rowcount
    finally:
      cursor.close()
  # End of execute_many()
# End of SQLiteClient