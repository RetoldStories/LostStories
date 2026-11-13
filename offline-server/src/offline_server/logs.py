"""Logging to the console and a rotating log file (loguru).

Levels: DEBUG for static files and downloads, INFO for API calls, WARNING for
unhandled calls, missing files and the client's own error reports, ERROR with a
traceback for failures in the server. Never logged: headers, request bodies
(except the client's error text), tokens and account ids.
"""

import logging
import sys

from loguru import logger

CONSOLE_FORMAT = (
  "<green>{time:HH:mm:ss}</green> <level>{level:<7}</level> {message}"
)
FILE_FORMAT = "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<7} | {extra[client]:<21} | {message}"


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


def setup(settings, file=None):
  """Console plus file sink. `file` overrides settings.file."""
  file = file or settings.file
  logger.remove()
  logger.configure(extra={"client": "-"})
  logger.add(
    sys.stderr,
    level=settings.console_level,
    format=CONSOLE_FORMAT,
    backtrace=False,
    diagnose=False,
  )
  if file:
    file.parent.mkdir(parents=True, exist_ok=True)
    logger.add(
      file,
      level=settings.file_level,
      format=FILE_FORMAT,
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
  logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
  return file
