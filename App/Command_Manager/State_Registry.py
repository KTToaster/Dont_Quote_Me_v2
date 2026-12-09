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

async def _end(state:StateManager) -> Response:
  """Registers the `StateManager.endGame()` command.
  Args:
    settings (SettingsManager): The StateManager that invokes the command.
  Returns:
    Response: A response consisting of a operation status code and a message that can be returned to the user.
  """
  return await state.endGame()
# End of _end()

## CONSTANTS ##
STATE_REGISTER: dict[str,Callable[[StateManager], Coroutine[Any, Any, Response]]] = {
  "/play": _play,
  "/next": _play,
  "/end": _end
}