"""Logging to the console and a rotating log file (loguru).

Levels: DEBUG for static files and downloads, INFO for API calls, WARNING for
unhandled calls, missing files and the client's own error reports, ERROR with a
traceback for failures in the server. Never logged: headers, request bodies
(except the client's error text), tokens and account ids.

The game's own log (records bound with game=True) goes to its own file with
the game's time and source; errors from it also to the console and server log,
marked "game:".
"""

import logging
import sys

from loguru import logger

ERROR = logger.level("ERROR").no

CONSOLE_FORMAT = "<green>{time:HH:mm:ss}</green> <level>{level:<7}</level> {extra[tag]}{message}"
FILE_FORMAT = "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<7} | {extra[client]:<21} | {extra[tag]}{message}"
GAME_FORMAT = "{extra[game_time]} | {level:<7} | {extra[source]} | {message}"


class InterceptHandler(logging.Handler):
  """Route records of the standard logging module (e.g. asyncio) to loguru."""

  def emit(self, record):
    try:
      level = logger.level(record.levelname).name
    except ValueError:
      level = record.levelno
    logger.opt(depth=6, exception=record.exc_info).log(
      level, record.getMessage()
    )


def server_record(record):
  """Server records, and the game's errors."""
  return not record["extra"].get("game") or record["level"].no >= ERROR


def game_record(record):
  return bool(record["extra"].get("game"))


def setup(settings, file=None):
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
