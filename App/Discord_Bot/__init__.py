## IMPORTS ##
import asyncio

from App.Discord_Bot.Client import Client

## CONSTANTS ##
CACHE_LENGTH:int = 32                   # The maximum number of clients stored in the clientCache Object.
CACHE_TIMEOUT:int = 600                 # The maximum number of seconds to keep an unused client in the clientCache object.
CACHE_TIMER:int = int(CACHE_TIMEOUT/20) # The number of seconds to wait between checking the cache for timed-out objects.
SYNC_TIMER:int = 30                     # The number of seconds to wait between synchronisation of a cached Object.
LOG_FOLDER_PATH = "App/logs/"           # The folder to write operation logs into.
