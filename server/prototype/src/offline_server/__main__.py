"""The core server alone: python -m offline_server --config server.toml.

The management program (server/manager/, issue 058) starts the server with this
entry point; it takes the options of the old `offline-server serve` and
nothing else (no prepare, no certs). Settings: server.toml.
"""

import argparse
import io
import sys
from collections.abc import Sequence
from pathlib import Path


def main(argv: Sequence[str]) -> None:
  # UTF-8 output (Japanese names), even in a pipe or another code page.
  for stream in (sys.stdout, sys.stderr):
    if isinstance(stream, io.TextIOWrapper):
      stream.reconfigure(encoding="utf-8")
  parser = argparse.ArgumentParser(
    prog="python -m offline_server",
    description="Start the server with the settings from --config.",
  )
  parser.add_argument(
    "--config", type=Path, required=True, help="TOML settings file"
  )
  parser.add_argument("--host", help="listen address, overrides [server] host")
  parser.add_argument("--port", type=int, help="port, overrides [server] port")
  parser.add_argument(
    "--http",
    action="store_true",
    help="plain HTTP even if the config names cert and key",
  )
  parser.add_argument(
    "--log", type=Path, help="log file, overrides [logging] file"
  )
  args = parser.parse_args(argv)
  from offline_server import server

  server.serve(
    config=args.config,
    host=args.host,
    port=args.port,
    http=args.http,
    log=args.log,
  )


if __name__ == "__main__":
  main(sys.argv[1:])
