"""Server settings from a TOML file (default: server.toml).

Relative paths are resolved against the folder of the config file, so the
server can be started from anywhere. Unknown keys or sections are rejected at
start. The command line overrides only [server] host and port, [logging] file
(--log), and the certificate (--http). Each setting is explained below and in
server.toml.
"""

import tomllib
from pathlib import Path
from typing import Literal, overload

from pydantic import BaseModel, ConfigDict


class Settings(BaseModel):
  model_config = ConfigDict(extra="forbid")


class ServerSettings(Settings):
  host: str = "127.0.0.1"
  port: int = 8080
  # Both or neither: with them the server speaks HTTPS.
  cert: Path | None = None
  key: Path | None = None


class DatabaseSettings(Settings):
  # "files": one folder (database.py). Accounts and our changes to the
  # default rules, pilots and KMFs.
  kind: Literal["files"] = "files"
  path: Path = Path("data")


class ContentSettings(Settings):
  # Web app folders, searched in order; the first is the web app
  # (offline-server prepare webapp).
  web: list[Path]
  master: Path
  addressables: Path | None = None
  filelist: Path | None = None
  raw_data: Path | None = None
  # Training rooms and card tables (offline-server prepare training).
  training: Path | None = None
  # Gacha pools and rates (offline-server prepare gacha).
  gacha: Path | None = None
  # Quest and chapter definitions (offline-server prepare quests).
  quests: Path | None = None
  # Captured battle data per quest (offline-server prepare battles).
  battles: Path | None = None
  # Default game rules, one TOML file per topic (rules.py).
  rules: Path = Path("rules")


class PrepareSettings(Settings):
  # What offline-server prepare reads (prepare/__init__.py). Copies of the
  # web view's Cache folder, one folder each with Cache in it.
  cache_copies: Path | None = None
  # Folders of split captures; each subfolder is one capture.
  captures: list[Path] = []
  # The contribution store (cgls contrib merge).
  contributions: Path | None = None
  # Where the web-files step writes; its web/ folder belongs in [content] web.
  web_files: Path | None = None


class LoggingSettings(Settings):
  # Log file next to the console output; "" for none.
  file: Path | None = Path("data/server.log")
  console_level: str = "INFO"
  # DEBUG also records every static file and download.
  file_level: str = "DEBUG"
  # loguru values: a size ("10 MB") or a time ("1 day").
  rotation: str = "10 MB"
  # Number of rotated files to keep, or an age ("1 week").
  retention: int | str = 10
  # One JSON object per line instead of text.
  json_lines: bool = False
  # The game's own log, forwarded by the BepInEx plugin (POST /cgls/log);
  # "" for none. Same rotation and retention as file.
  game_file: Path | None = Path("data/game.log")


class LoginSettings(Settings):
  # Serve every request with one fixed account (tutorial finished, minimal
  # made-up data from seed.py), whatever X-User-Identity says. For testing
  # the game past the title; new accounts and the tutorial need it off.
  fixed_user: bool = False


class Config(Settings):
  server: ServerSettings = ServerSettings()
  database: DatabaseSettings = DatabaseSettings()
  content: ContentSettings
  prepare: PrepareSettings = PrepareSettings()
  logging: LoggingSettings = LoggingSettings()
  login: LoginSettings = LoginSettings()


@overload
def resolve(base: Path, path: Path) -> Path: ...
@overload
def resolve(base: Path, path: Path | None) -> Path | None: ...
def resolve(base: Path, path: Path | None) -> Path | None:
  return path if path is None or path.is_absolute() else (base / path).resolve()


def load(path: str | Path) -> Config:
  path = Path(path).resolve()
  with open(path, "rb") as f:
    config = Config.model_validate(tomllib.load(f))
  base = path.parent
  s, c = config.server, config.content
  for name in ("file", "game_file"):
    if getattr(config.logging, name) == Path():
      setattr(config.logging, name, None)
  for section, names in (
    (s, ("cert", "key")),
    (config.database, ("path",)),
    (
      c,
      (
        "master",
        "addressables",
        "filelist",
        "raw_data",
        "training",
        "gacha",
        "quests",
        "battles",
        "rules",
      ),
    ),
    (config.prepare, ("cache_copies", "contributions", "web_files")),
    (config.logging, ("file", "game_file")),
  ):
    for name in names:
      setattr(section, name, resolve(base, getattr(section, name)))
  c.web = [resolve(base, p) for p in c.web]
  config.prepare.captures = [resolve(base, p) for p in config.prepare.captures]
  if (s.cert is None) != (s.key is None):
    raise SystemExit(f"{path}: server.cert and server.key go together")
  return config
