## IMPORTS ##
from collections.abc import Callable, Coroutine
from typing import Any

from App.Command_Manager.Parser import Parser
from App.Game_Manager.PlayerManager import PlayerManager
from App.Helpers.Response import Response, Status

## STATIC METHODS ##
async def _create_player(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.create_player()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name = args[0]
  except:
    return Response(Status.BAD_REQUEST, "No Name Given.")  
  return await players.create_player(name)
# End of _create_player()

async def _create_alias(players:PlayerManager, args:list[str]) -> Response|list[Response]:
  """Registers the `PlayerManager.create_alias()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name, aliases and flags to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, aliases, flags = Parser.parse_all(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  
  responses:list[Response] = []
  for alias in aliases:
    responses.append(await players.create_alias(name, alias, *flags))
  return responses
# End of _create_alias()

async def _add_player(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.add_player()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name and flags to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await players.add_player(name, *flags)          
# End of _add_player()

async def _delete_player(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.delete_player()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name and flags to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await players.delete_player(name, *flags)
# End of _delete_player()

async def _delete_alias(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.delete_alias()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the alias and flags to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await players.delete_alias(name, *flags)
# End of _delete_alias()

async def _remove_player(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.remove_player()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the alias and flags to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await players.remove_player(name, *flags)
# End of _remove_player()

async def _list_players(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.list_players()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await players.list_players()
# End of _list_players() 

async def _list_active(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.list_active()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await players.list_active_players()
# End of _list_active()

async def _inspect_player(players:PlayerManager, args:list[str]) -> Response:
  """Registers the `PlayerManager.inspect_player()` command.
  Args:
    players (PlayerManager): The PlayerManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name and flags to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await players.inspect_player(name, *flags)
# End of _inspect_player()

## CONSTANTS ##
PLAYER_REGISTER: dict[str,Callable[[PlayerManager, list[str]], Coroutine[Any,Any,Response]|Coroutine[Any,Any,Response|list[Response]]]] = {
  "/createplayer":_create_player,
  "/createalias":_create_alias,
  "/addplayer":_add_player,
  "/deleteplayer":_delete_player,
  "/deletealias":_delete_alias,
  "/removeplayer":_remove_player,
  "/listplayers":_list_players,
  "/listactive":_list_active,
  "/inspectplayer":_inspect_player,
}