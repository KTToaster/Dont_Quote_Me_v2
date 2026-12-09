## IMPORTS ##
from collections.abc import Callable, Coroutine
from typing import Any

from App.Command_Manager.Parser import Parser
from App.Game_Manager.SettingsManager import SettingsManager
from App.Helpers.Response import Response, Status

## STATIC METHODS ##
async def _quoteChannel(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.setQuoteChannel()` command.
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
  return await settings.setQuoteChannel(channel)
# End of _quoteChannel()

async def _roundLimit(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.setRoundLimit()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the round limit to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    limit = Parser.parseNumber(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)  
  return await settings.setRoundLimit(limit)
# End of _roundLimit()

async def _allowAliases(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.allowAliases()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the whether or not to allow aliases.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    allow = Parser.parseBoolean(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.allowAliases(allow)
# End of _allowAliases()

async def _scrapeFrom(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.setScrapeFrom()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the date & time to scrape from.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    timestamp = Parser.parseDateTime(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.setScrapeFrom(timestamp)
# End of _scrapeFrom()

async def _scrapeTo(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.setScrapeTo()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the date & time to scrape to.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    timestamp = Parser.parseDateTime(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.setScrapeTo(timestamp)
# End of _scrapeTo()

async def _saveRuleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.saveRuleset()` command.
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
  return await settings.saveRuleset(name)
# End of _saveRuleset()

async def _loadRuleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.loadRuleset()` command.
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
  return await settings.loadRuleset(name)
# End of _loadRuleset()

async def _deleteRuleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.deleteRuleset()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parseNameAndFlags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.deleteRuleset(name, *flags)
# End of _deleteRuleset()

async def _listRulesets(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.listRulesets()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await settings.listRulesets()
# End of _listRulesets()

async def _inspectRuleset(settings:SettingsManager, args:list[str]) -> Response:
  """Registers the `SettingsManager.setScrapeFrom()` command.
  Args:
    settings (SettingsManager): The SettingsManager that invokes the command.
    args (list[str]): The user's message in tokenised form, indicating the name to pass into the function.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  try:
    name, flags = Parser.parseNameAndFlags(args)
  except SyntaxError as e:
    return Response(Status.BAD_REQUEST, e.msg)
  return await settings.inspectRuleset(name, flags)
# End of _inspectRuleset()

## CONSTANTS ##
SETTINGS_REGISTER: dict[str,Callable[[SettingsManager, list[str]], Coroutine[Any, Any, Response]]] = {
  "/quotechannel":_quoteChannel,
  "/roundlimit":_roundLimit,
  "/allowaliases":_allowAliases,
  "/scrapefrom":_scrapeFrom,
  "/scrapeto":_scrapeTo,
  "/saveruleset":_saveRuleset,
  "/loadruleset":_loadRuleset,
  "/deleteruleset":_deleteRuleset,
  "/listrulesets":_listRulesets,
  "/inspectruleset":_inspectRuleset,
}