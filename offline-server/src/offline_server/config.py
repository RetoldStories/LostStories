"""Server settings from a TOML file (default: server.toml).

Relative paths are resolved against the folder of the config file, so the
server can be started from anywhere.
"""

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class Settings(BaseModel):
  model_config = ConfigDict(extra="forbid")


class ServerSettings(Settings):
  host: str = "127.0.0.1"
  port: int = 8080
  # Both or neither: with them the server speaks HTTPS.
  cert: Path | None = None
  key: Path | None = None
  db: Path = Path("data/server.sqlite3")
  # Optional JSON lines file with one record per request.
  log: Path | None = None


class ContentSettings(Settings):
  # Web app folders, searched in order.
  web: list[Path]
  master: Path
  models: Path
  addressables: Path | None = None
  filelist: Path | None = None
  raw_data: Path | None = None


class LoginSettings(Settings):
  # Answer a missing or unknown X-User-Identity with the default account
  # (tutorial finished) instead of no user, so the client takes the
  # existing-account path on the title page.
  always_user: bool = False


class Config(Settings):
  server: ServerSettings = ServerSettings()
  content: ContentSettings
  login: LoginSettings = LoginSettings()


def resolve(base, path):
  return path if path is None or path.is_absolute() else (base / path).resolve()


def load(path):
  path = Path(path).resolve()
  with open(path, "rb") as f:
    config = Config.model_validate(tomllib.load(f))
  base = path.parent
  s, c = config.server, config.content
  for section, names in (
    (s, ("cert", "key", "db", "log")),
    (c, ("master", "models", "addressables", "filelist", "raw_data")),
  ):
    for name in names:
      setattr(section, name, resolve(base, getattr(section, name)))
  c.web = [resolve(base, p) for p in c.web]
  if (s.cert is None) != (s.key is None):
    raise SystemExit(f"{path}: server.cert and server.key go together")
  return config
