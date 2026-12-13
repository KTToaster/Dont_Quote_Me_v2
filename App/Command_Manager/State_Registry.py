## IMPORTS ##
from collections.abc import Callable, Coroutine
from typing import Any

from App.Game_Manager.StateManager import StateManager
from App.Helpers.Response import Response

## STATIC METHODS ##
async def _play(state:StateManager) -> Response:
  """Registers the `StateManager.play()` command.
  Args:
    settings (SettingsManager): The StateManager that invokes the command.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await state.play()
# End of _play()

async def _show_context(state:StateManager) -> Response:
  """Registers the `StateManager.show_context()` command.
  Args:
    settings (SettingsManager): The StateManager that invokes the command.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await state.show_context()
# End of _show_context()

async def _end(state:StateManager) -> Response:
  """Registers the `StateManager.end_game()` command.
  Args:
    settings (SettingsManager): The StateManager that invokes the command.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await state.end_game()
# End of _end()

## CONSTANTS ##
STATE_REGISTER: dict[str,Callable[[StateManager], Coroutine[Any, Any, Response]]] = {
  "/play": _play,
  "/next": _play,
  "/context": _show_context,
  "/end": _end
}