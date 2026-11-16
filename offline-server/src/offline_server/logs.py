"""Logging to the console and a rotating log file (loguru).

One line per request (Handler.note in server.py): method, path, status,
duration and details (account=fixed|known|none and the placeholder count for
pages, the action and its changed models, unhandled=yes); the file also has
the client address. Connections that end without a request are noted at DEBUG,
for example a client that rejected our certificate after the handshake.

Levels: DEBUG for static files and downloads (file only by default), INFO for
API calls and start-up (config file, log file, listen address), WARNING for
unhandled calls, 404s, failed TLS handshakes, action errors and the client's
own error reports (POST system/logger, `{"error": "<text> page:<page>"}`,
logged as `client error report: <text>`, cut at 2,000 characters), ERROR with
a traceback but no local variable values for failures in the server (answered
500). Never logged: headers, request bodies (except the client's error text),
tokens and account ids.

The game's own log (POST /cgls/log from our BepInEx plugin, records bound
with game=True) goes to [logging] game_file with the game's time, level and
source, BepInEx levels mapped by server.GAME_LEVELS (Fatal to CRITICAL,
Message and Info to INFO). Its errors also go to the console and the server
log, marked "game:".
"""

import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

from offline_server.config import LoggingSettings

if TYPE_CHECKING:
  from loguru import Record

ERROR = logger.level("ERROR").no

CONSOLE_FORMAT = "<green>{time:HH:mm:ss}</green> <level>{level:<7}</level> {extra[tag]}{message}"
FILE_FORMAT = "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<7} | {extra[client]:<21} | {extra[tag]}{message}"
GAME_FORMAT = "{extra[game_time]} | {level:<7} | {extra[source]} | {message}"


class InterceptHandler(logging.Handler):
  """Route records of the standard logging module (e.g. asyncio) to loguru."""

  def emit(self, record: logging.LogRecord) -> None:
    level: str | int
    try:
      level = logger.level(record.levelname).name
    except ValueError:
      level = record.levelno
    logger.opt(depth=6, exception=record.exc_info).log(
      level, record.getMessage()
    )


def server_record(record: "Record") -> bool:
  """Server records, and the game's errors."""
  return not record["extra"].get("game") or record["level"].no >= ERROR


def game_record(record: "Record") -> bool:
  return bool(record["extra"].get("game"))


def setup(settings: LoggingSettings, file: Path | None = None) -> Path | None:
  """Console, server file and game file sinks. `file` overrides settings.file."""
  file = file or settings.file
  logger.remove()
  logger.configure(extra={"client": "-", "tag": ""})
  logger.add(
    sys.stderr,
    level=settings.console_level,
    format=CONSOLE_FORMAT,
    filter=server_record,
    backtrace=False,
    diagnose=False,
  )
  if file:
    file.parent.mkdir(parents=True, exist_ok=True)
    logger.add(
      file,
      level=settings.file_level,
      format=FILE_FORMAT,
      filter=server_record,
      serialize=settings.json_lines,
      rotation=settings.rotation,
      retention=settings.retention,
      encoding="utf-8",
      # Request threads write concurrently; a queue keeps lines whole.
      enqueue=True,
      # Tracebacks without local variable values, which could hold tokens.
      backtrace=True,
      diagnose=False,
    )
  if settings.game_file:
    settings.game_file.parent.mkdir(parents=True, exist_ok=True)
    logger.add(
      settings.game_file,
      level="DEBUG",
      format=GAME_FORMAT,
      filter=game_record,
      serialize=settings.json_lines,
      rotation=settings.rotation,
      retention=settings.retention,
      encoding="utf-8",
      enqueue=True,
    )
  logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
  return file
