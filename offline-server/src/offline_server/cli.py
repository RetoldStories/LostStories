"""offline-server: run our offline server and build what it needs.

Commands (each reads its settings from server.toml, or --config):
  serve     start the server (server.py)
"""

import io
import sys
from pathlib import Path

from cyclopts import App

# Only the first docstring line: the rest documents the module for readers.
app = App(name="offline-server", help=(__doc__ or "").splitlines()[0])


@app.command
def serve(
  *,
  config: Path = Path("server.toml"),
  host: str | None = None,
  port: int | None = None,
  http: bool = False,
  log: Path | None = None,
  reset_fixed_user: bool = False,
) -> None:
  """Start the server with the settings from CONFIG.

  Parameters
  ----------
  config
      TOML settings file, see server.toml.
  host
      Listen address, overrides [server] host.
  port
      Port, overrides [server] port.
  http
      Plain HTTP even if the config names cert and key.
  log
      Log file, overrides [logging] file.
  reset_fixed_user
      Delete the fixed account first, so it is made again from the rules.
  """
  from offline_server import server

  server.serve(
    config=config,
    host=host,
    port=port,
    http=http,
    log=log,
    reset_fixed_user=reset_fixed_user,
  )


def main() -> None:
  """The entry point: UTF-8 output (Japanese names), even in a pipe or a
  console with another code page, then the commands."""
  for stream in (sys.stdout, sys.stderr):
    if isinstance(stream, io.TextIOWrapper):
      stream.reconfigure(encoding="utf-8")
  app()
