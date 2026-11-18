"""offline-server: run our offline server and build what it needs.

Commands (each reads its settings from server.toml, or --config):
  serve     start the server (server.py)
  prepare   build the data the server reads from local copies (prepare/)
  certs     a local CA and the server's TLS certificate (certs.py)
"""

import io
import ipaddress
import sys
from pathlib import Path
from typing import Literal

from cyclopts import App

from offline_server import config as settings

# The steps of offline-server prepare (prepare.STEPS).
type Step = Literal[
  "webapp", "web-files", "quests", "battles", "training", "gacha", "filelist"
]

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


@app.command
def prepare(*steps: Step, config: Path = Path("server.toml")) -> None:
  """Build the data the server reads, from local copies only.

  Reads the cache copies, captures and contributions named in [prepare] and
  writes where [content] says the server reads it. Without STEPS all of them,
  in this order: webapp, web-files, quests, battles, training, gacha,
  filelist.

  Parameters
  ----------
  steps
      Only these steps (still in their order).
  config
      TOML settings file, see server.toml.
  """
  from offline_server import prepare as build

  build.run(settings.load(config), list(steps))


def local(host: str) -> bool:
  """Loopback or unspecified addresses: not worth a certificate entry."""
  if host == "localhost":
    return True
  try:
    address = ipaddress.ip_address(host)
  except ValueError:
    return False
  return address.is_loopback or address.is_unspecified


@app.command
def certs(*hosts: str, config: Path = Path("server.toml")) -> None:
  """Make a local CA (reused if present) and the server's TLS certificate.

  Writes [server] cert and key, and the CA next to them.

  Parameters
  ----------
  hosts
      Host names and IP addresses the certificate is valid for; the first is
      also its common name. Default: app.lost-stories.net and [server] host
      (unless that is a loopback address).
  config
      TOML settings file, see server.toml.
  """
  from offline_server import certs as tls

  s = settings.load(config).server
  if s.cert is None or s.key is None:
    raise SystemExit(f"{config}: set [server] cert and key first")
  names = list(hosts) or ["app.lost-stories.net"]
  if not hosts and not local(s.host):
    names.append(s.host)
  tls.main(s.cert, s.key, names)


def main() -> None:
  """The entry point: UTF-8 output (Japanese names), even in a pipe or a
  console with another code page, then the commands."""
  for stream in (sys.stdout, sys.stderr):
    if isinstance(stream, io.TextIOWrapper):
      stream.reconfigure(encoding="utf-8")
  app()
