## IMPORTS ##
from collections.abc import Callable, Coroutine
from typing import Any

from App.Command_Manager.Parser import Parser
from App.Game_Manager.SettingsManager import SettingsManager
from App.Helpers.Response import Response, Status

## STATIC METHODS ##
async def _quote_channel(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.set_quote_channel()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the channel ID to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    channel = args[0]
    # TODO: Validate channel
  except:
    return Response(Status.BAD_REQUEST, "No Channel Given.")
  return await settings.set_quote_channel(channel)
# End of _quote_channel()

async def _round_limit(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.set_round_limit()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the round limit to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    limit = Parser.parse_num(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)  
  return await settings.set_round_limit(limit)
# End of _round_limit()

async def _allow_aliases(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.allow_aliases()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the whether or not to allow aliases.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    allow = Parser.parse_bool(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.allow_aliases(allow)
# End of _allow_aliases()

async def _scrape_from(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.set_scrape_from()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the date & time to scrape from.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    timestamp = Parser.parse_datetime(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.set_scrape_from(timestamp)
# End of _scrape_from()

async def _scrape_to(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.set_scrape_to()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the date & time to scrape to.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    timestamp = Parser.parse_datetime(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.set_scrape_to(timestamp)
# End of _scrape_to()

async def _save_ruleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.save_ruleset()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name = args[0]
  except:
    return Response(Status.BAD_REQUEST, "No name Given.")
  return await settings.save_ruleset(name)
# End of _save_ruleset()

async def _load_ruleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.load_ruleset()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name = args[0]
  except:
    return Response(Status.BAD_REQUEST, "No name Given.")
  return await settings.load_ruleset(name)
# End of _load_ruleset()

async def _delete_ruleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.delete_ruleset()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.delete_ruleset(name, *flags)
# End of _delete_ruleset()

async def _list_rulesets(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.list_rulesets()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await settings.list_rulesets()
# End of _list_rulesets()

async def _inspect_ruleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.set_scrape_from()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parse_name_and_flags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.inspect_ruleset(name, flags)
# End of _inspect_ruleset()

## CONSTANTS ##
SETTINGS_REGISTER: dict[str,Callable[[SettingsManager, list[str]], Coroutine[Any, Any, Response]]] = {
  "/quotechannel":_quote_channel,
  "/roundlimit":_round_limit,
  "/allowaliases":_allow_aliases,
  "/scrapefrom":_scrape_from,
  "/scrapeto":_scrape_to,
  "/saveruleset":_save_ruleset,
  "/loadruleset":_load_ruleset,
  "/deleteruleset":_delete_ruleset,
  "/listrulesets":_list_rulesets,
  "/inspectruleset":_inspect_ruleset,
}