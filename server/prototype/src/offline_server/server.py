"""Local stand-in for the game's web server (prototype).

Usage: offline-server serve [--config server.toml] [--host H] [--port P] [--http]
                            [--log F]   (cli.py)
Settings come from the TOML config (see server.toml); --host, --port and --log
override its [server] section, --http ignores its cert and key.
Binds to 127.0.0.1 unless host names another local address (for a test VM on
an internal switch). With cert and key it speaks HTTPS. Never contacts any
other host.
Serves:  /web/<path>         static files from the [content] web folders, in order
         /api/page/<Page>    one JSON object keyed by the requested model ids (value=a,b,c):
                             master lists replayed from master; account models from the
                             store for the account (X-User-Identity, or the fixed account
                             with [login] fixed_user): `user` and `gameUser` left out
                             while missing, so the client creates an account, other
                             objects {} and lists [] when empty; other models as empty
                             placeholders; page fields of its own (PAGE_EXTRAS) empty
         /api/user/create    new account in the store (one JSON file), answered with its `user`
         /api/gacha/result/<id>  GET: one past gacha pull of the account (gacha history)
         /api/<action>       POST: an action registered in actions.py, for the
                             account in X-User-Identity; answers with the rows it
                             changed, or 409 with title and errorTxt
         /cgls/log           POST: the game's log, forwarded by our BepInEx plugin
                             (lines of time, level, source, message; tab separated),
                             written to [logging] game_file
         /ab/release/latest/StandaloneWindows64/   the game's CDN root (GET and HEAD):
           catalog.hash, catalog.json, Json_catalog.*, Binary_catalog.*   from addressables
           filelist.json                                                  from filelist
           <any other path>                                               from raw_data
         everything else     answered with 200 {} and logged
Every request is logged to the console and a log file ([logging], see logs.py):
method, path, status, duration and client address, never headers, bodies, tokens
or account ids. The client's own error reports (system/logger) are logged with
their text. Unknown files answer 404.
"""

import json
import mimetypes
import re
import socket
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import parse_qs, unquote, urlsplit

from loguru import logger

from offline_server import (
  actions,
  battles,
  cards,
  challenges,
  daily,
  database,
  deck,
  expedition,
  gacha,
  kmf,
  login,
  logs,
  money,
  presents,
  profile,
  quests,
  rules,
  seed,
  shop,
  stamina,
  training,
)
from offline_server import config as settings
from offline_server.store import Store, now
from offline_server.wire import Json, Seed

if TYPE_CHECKING:
  from loguru import Logger

# Modules imported only to register their actions (@action).
ACTION_MODULES = (
  deck,
  money,
  stamina,
  quests,
  battles,
  daily,
  shop,
  cards,
  challenges,
  expedition,
  kmf,
  profile,
)

TYPES = {
  ".js": "application/javascript",
  ".html": "text/html; charset=utf-8",
  ".css": "text/css",
  ".json": "application/json; charset=utf-8",
  ".webp": "image/webp",
  ".hash": "text/plain",
}
# Account models left out while the account has none, because the client
# treats a present model as an existing account.
ACCOUNT_MODELS = {"user", "gameUser"}
# Models a page answer carries even when not requested (seen in the capture).
PAGE_ALWAYS: dict[str, list[str]] = {
  "MyPage": ["gameUser"],
  "QuestTop": ["anotherQuestDetailList"],
}
# Page fields every quest page has (seen in the captures of 2026-11-14 to 17).
QUEST_PAGE: Json = {"eventList": [], "campaignList": [], "viewIconList": []}
QUEST_PAGES = [
  "QuestTop",
  "MainStoryTop",
  "EventStoryTop",
  "DailyQuestTop",
  "SideQuestTop",
  "AnotherQuestTop",
  "RootEntangleTop",
  "QuestBackground",
  "QuestResult",
]
# Page fields that are not models (seen in the capture), answered empty for
# now (your decision, 2026-11-15). MyPage's login bonus fields (loginBonusList,
# loginBonusTotalList, loginBonusPeriod and the other *LoginBonus*List) are
# left out here and added by login.py on the page that makes the day's login:
# the client opens a bonus popup for any such list present, even an
# empty one, and that popup cannot render without days (black screen, VM test
# 2026-11-15). The real server leaves out the bonuses that are not due.
PAGE_EXTRAS: dict[str, Json] = {
  "TopPage": {"eventList": [], "campaignList": [], "viewIconList": []},
  "MyPage": {
    "guildMemberNum": 0,
    "eventList": [],
    "campaignList": [],
    "roomId": "",
    "openedFreeGacha": False,
    "viewIconList": [],
    "presentCount": 0,
  },
  **{page: QUEST_PAGE for page in QUEST_PAGES},
  # The gacha history page (capture of 2026-11-16): the campaigns and events
  # are the quest pages' fields; its list comes from gacha.page_fields.
  "GachaHistory": QUEST_PAGE,
  "ShopTop": QUEST_PAGE,
  "MissionTop": QUEST_PAGE,
  "ExpeditionTop": QUEST_PAGE,
  "ExpeditionMap": QUEST_PAGE,
}


def is_account_model(key: str) -> bool:
  return key == "gameUser" or key.startswith("user")


CDN_PREFIX = "/ab/release/latest/StandaloneWindows64/"
CATALOG_FILES = {
  "catalog.hash",
  "catalog.json",
  "Json_catalog.hash",
  "Json_catalog.json",
  "Binary_catalog.hash",
  "Binary_catalog.json",
}
CHUNK = 1024 * 1024
# The client reports its JavaScript errors here as {"error": "<text> page:<page>"}.
CLIENT_ERROR_PATH = "/api/system/logger"
CLIENT_ERROR_MAX = 2000
# Log entries from our BepInEx plugin (plugins/CglsRedirect).
GAME_LOG_PATH = "/cgls/log"
GAME_LOG_MAX = 8 * 1024 * 1024
# BepInEx log levels to loguru levels.
GAME_LEVELS = {
  "Fatal": "CRITICAL",
  "Error": "ERROR",
  "Warning": "WARNING",
  "Message": "INFO",
  "Info": "INFO",
  "Debug": "DEBUG",
}
UNESCAPES = {"n": "\n", "t": "\t", "\\": "\\"}


# The web app's table of storage keys: every model id with its kind.
STORAGE_KEYS = "js/common/storageKey.js"


def model_kinds(web_roots: list[Path]) -> dict[str, str]:
  """Model kinds by model name ("collection" or "model"), from the web app's
  storage keys (the first web folder that has them)."""
  for root in web_roots:
    path = root / STORAGE_KEYS
    if path.is_file():
      text = path.read_text(encoding="utf-8")
      return dict(re.findall(r'([A-Za-z0-9_]+):"(model|collection)"', text))
  raise SystemExit(
    f"no {STORAGE_KEYS} in the [content] web folders:"
    " run offline-server prepare webapp"
  )


def unescape(text: str) -> str:
  """Undo the plugin's escaping of backslash, tab and line breaks."""
  out: list[str] = []
  chars = iter(text)
  for c in chars:
    if c == "\\":
      n = next(chars, "")
      c = UNESCAPES.get(n, "\\" + n)
    out.append(c)
  return "".join(out)


def inside(root: Path, rel: str) -> Path | None:
  """Resolve rel below root, or None if it escapes the folder or is not a file."""
  target = (root / rel).resolve()
  if root.resolve() in target.parents and target.is_file():
    return target
  return None


@dataclass
class Site:
  """What the request handlers serve, from the settings."""

  web_roots: list[Path]
  master: Path
  # Model kinds by name (model_kinds)
  kinds: dict[str, str]
  addressables: Path | None
  filelist: Path | None
  raw_data: Path | None
  store: Store
  fixed_user: bool
  seed: Seed


class Handler(BaseHTTPRequestHandler):
  server_version = "offline-stub"
  # Set per connection (handle) and per request (handle_any).
  requests: int = 0
  started: float = 0.0
  log: "Logger"

  @property
  def site(self) -> Site:
    return cast(Server, self.server).site

  def log_message(self, format: str, *args: Any) -> None:
    pass

  def reply_json(self, data: Json) -> None:
    """Answer 200 with the envelope fields every API response carries,
    first, as the real server does."""
    data = {"resultCode": "success", "currentTime": now(), **data}
    self.reply(200, json.dumps(data, ensure_ascii=False).encode("utf-8"))

  def run_action(self, name: str, body: bytes) -> None:
    """A registered action (actions.py) for the account in X-User-Identity."""
    store = self.site.store
    sns_user_id, _ = self.account()
    try:
      content_type = self.headers.get("Content-Type", "").lower()
      text = body.decode("utf-8")
      payload = json.loads(text) if text and "json" in content_type else text
    except ValueError:
      self.reply(400, b"bad request", "text/plain")
      self.note(400, "WARNING", action=name)
      return
    try:
      answer = actions.run(store, name, sns_user_id, payload)
    except actions.ActionError as e:
      error = json.dumps(e.answer(), ensure_ascii=False).encode("utf-8")
      self.reply(actions.ERROR_STATUS, error)
      self.note(actions.ERROR_STATUS, "WARNING", action=name, error=e.title)
      return
    self.reply_json(answer)
    self.note(200, action=name, changed=",".join(answer) or "-")

  def reply(
    self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8"
  ) -> None:
    self.send_response(code)
    self.send_header("Content-Type", ctype)
    self.send_header("Content-Length", str(len(body)))
    self.end_headers()
    if self.command != "HEAD":
      self.wfile.write(body)

  def note(self, code: int, level: str = "INFO", **extra: object) -> None:
    """One log line per request: method, path, status, duration, details."""
    path = urlsplit(self.path).path
    ms = (time.perf_counter() - self.started) * 1000
    details = " ".join(f"{k}={v}" for k, v in extra.items())
    self.log.bind(
      method=self.command, path=path, code=code, ms=round(ms), **extra
    ).log(
      level,
      "{} {} -> {} {:.0f} ms{}",
      self.command,
      path,
      code,
      ms,
      f" {details}" if details else "",
    )

  def send_file(self, target: Path) -> None:
    ctype = (
      TYPES.get(target.suffix)
      or mimetypes.guess_type(target.name)[0]
      or "application/octet-stream"
    )
    size = target.stat().st_size
    self.send_response(200)
    self.send_header("Content-Type", ctype)
    self.send_header("Content-Length", str(size))
    self.end_headers()
    if self.command != "HEAD":
      try:
        with open(target, "rb") as f:
          while chunk := f.read(CHUNK):
            self.wfile.write(chunk)
      except ConnectionError:
        # Messages are pre-built: loguru leaves text without arguments as is.
        self.log.warning(
          f"client closed the connection while sending {target.name}"
        )
    self.note(200, "DEBUG", bytes=size)

  def not_found(self) -> None:
    self.reply(404, b"not found", "text/plain")
    self.note(404, "WARNING")

  def static(self, rel: str) -> None:
    rel = gacha.web_alias(rel)
    for root in self.site.web_roots:
      target = inside(root, rel)
      if target:
        self.send_file(target)
        return
    self.not_found()

  def cdn(self, rel: str) -> None:
    srv = self.site
    if rel in CATALOG_FILES:
      target = inside(srv.addressables, rel) if srv.addressables else None
    elif rel == "filelist.json":
      target = srv.filelist if srv.filelist and srv.filelist.is_file() else None
    else:
      target = inside(srv.raw_data, rel) if srv.raw_data else None
    if target:
      self.send_file(target)
    else:
      self.not_found()

  def account(self) -> tuple[str | None, Json | None]:
    """(snsUserId, user) of this request: the fixed account with [login]
    fixed_user, else the one in X-User-Identity (user None if unknown)."""
    store = self.site.store
    if self.site.fixed_user:
      user = store.fixed_user(self.site.seed)
      return user["snsUserId"], user
    sns_user_id = self.headers.get("X-User-Identity")
    return sns_user_id, store.find_user(sns_user_id)

  def account_model(
    self, sns_user_id: str | None, user: Json | None, key: str
  ) -> Json | list[Json] | None:
    """An account model from the store; None to leave it out."""
    store = self.site.store
    collection = self.site.kinds.get(key) == "collection"
    if user is None or sns_user_id is None:
      return None if key in ACCOUNT_MODELS else [] if collection else {}
    if key == "user":
      return user
    if collection:
      return actions.view(key, store.load_rows(sns_user_id, key))
    obj = store.load_object(sns_user_id, key)
    if obj is None and key in ACCOUNT_MODELS:
      return None
    return obj or {}

  def page(self, name: str, query: dict[str, list[str]]) -> None:
    ids = [x for x in (query.get("value", [""])[0]).split(",") if x]
    sns_user_id, user = self.account()
    if user is not None and "userTrainingList" in ids:
      actions.apply(self.site.store, user, training.refresh)
    if user is not None and "userGachaKindList" in ids:
      actions.apply(self.site.store, user, gacha.refresh)
    if user is not None and "userShopItemList" in ids:
      actions.apply(self.site.store, user, shop.refresh)
    if user is not None and any(m in ids for m in challenges.COUNTED):
      actions.apply(self.site.store, user, challenges.refresh)
    if user is not None and "userExpeditionAreaList" in ids:
      actions.apply(self.site.store, user, expedition.refresh)
    if user is not None and "userStatusList" in ids:
      actions.apply(self.site.store, user, stamina.refresh)
    if user is not None and {"userQuestList", "userChapterList"} & set(ids):
      actions.apply(self.site.store, user, quests.refresh)
      # Opening a chapter can move user.partId and chapterId.
      user = self.site.store.find_user(sns_user_id) or user
    # The first menu page of a day is the login: it pays the login bonus and
    # its answer carries the bonus popup's fields (login.py).
    login_fields: Json = {}
    if user is not None and name == "MyPage":
      login_fields = actions.apply(self.site.store, user, login.process)
    out: Json = {}
    missing: list[str] = []
    for key in dict.fromkeys(ids + PAGE_ALWAYS.get(name, [])):
      if (self.site.master / (key + ".json")).is_file():
        out[key] = rules.master_list(self.site.master, key)
      elif is_account_model(key):
        value = self.account_model(sns_user_id, user, key)
        if value is not None:
          out[key] = value
      else:
        out[key] = [] if self.site.kinds.get(key) == "collection" else {}
        missing.append(key)
    for key, value in PAGE_EXTRAS.get(name, {}).items():
      out.setdefault(key, json.loads(json.dumps(value)))

    # Page fields that depend on the account (they replace PAGE_EXTRAS).
    def no_rows(model: str) -> list[Json]:
      return []

    rows: Callable[[str], list[Json]] = (
      partial(self.site.store.load_rows, sns_user_id)
      if user and sns_user_id
      else no_rows
    )
    game_user = (
      self.site.store.load_object(sns_user_id, "gameUser") or {}
      if user and sns_user_id
      else {}
    )
    out.update(gacha.page_fields(name, rows, game_user))
    out.update(presents.page_fields(name, rows))
    out.update(shop.page_fields(name))
    out.update(challenges.page_fields(name))
    out.update(expedition.page_fields(name, rows("userExpeditionAreaList")))
    out.update(login_fields)
    self.reply_json(out)
    self.note(
      200,
      account="fixed" if self.site.fixed_user else "known" if user else "none",
      models=len(ids),
      placeholders=len(missing),
    )

  def gacha_result(self, pull_id: str) -> None:
    """One past gacha pull of the account, for the history screen."""
    sns_user_id, user = self.account()
    try:
      if user is None or sns_user_id is None:
        raise actions.ActionError("エラー", "アカウントが見つかりません。")
      answer = gacha.result(
        self.site.store.load_rows(sns_user_id, "gachaHistoryList"), pull_id
      )
    except actions.ActionError as e:
      error = json.dumps(e.answer(), ensure_ascii=False).encode("utf-8")
      self.reply(actions.ERROR_STATUS, error)
      self.note(actions.ERROR_STATUS, "WARNING", error=e.title)
      return
    self.reply_json(answer)
    self.note(200, account="fixed" if self.site.fixed_user else "known")

  def user_create(self) -> None:
    headers = self.headers
    user = self.site.store.create_user(
      viewer_id=headers.get("X-Viewer-Identity"),
      platform=headers.get("X-PlatForm", ""),
      model=headers.get("X-Client-Model-Name", ""),
      os=headers.get("X-Client-OS-Ver", ""),
    )
    self.reply_json({"user": user})
    self.note(200, account="created")

  def client_error(self, body: bytes) -> None:
    """Log the client's own error report, then answer like any action."""
    try:
      text = str(json.loads(body).get("error", ""))
    except (ValueError, AttributeError):
      text = body.decode("utf-8", "replace")
    if len(text) > CLIENT_ERROR_MAX:
      text = text[:CLIENT_ERROR_MAX] + " ..."
    self.log.warning(f"client error report: {text or '(empty)'}")
    self.reply_json({})
    self.note(200)

  def game_log(self, body: bytes) -> None:
    """Write the forwarded game log entries to the game log."""
    entries = 0
    for line in body.decode("utf-8", "replace").splitlines():
      cols = line.split("\t", 3)
      if len(cols) != 4:
        continue
      game_time, level, source, message = cols
      self.log.bind(
        game=True, tag="game: ", game_time=game_time, source=unescape(source)
      ).log(GAME_LEVELS.get(level, "INFO"), unescape(message))
      entries += 1
    self.reply(204, b"")
    self.note(204, "DEBUG", entries=entries)

  def handle(self) -> None:
    """Also notes connections that end without a request, e.g. a client
    that rejected our certificate after the TLS handshake."""
    self.requests = 0
    super().handle()
    if not self.requests:
      logger.bind(client="{}:{}".format(*self.client_address[:2])).debug(
        "connection closed without a request"
      )

  def handle_any(self) -> None:
    self.requests += 1
    self.started = time.perf_counter()
    self.log = logger.bind(client="{}:{}".format(*self.client_address[:2]))
    try:
      self.route()
    except ConnectionError:
      self.log.debug(f"client closed the connection: {self.path}")
    except Exception:  # noqa: BLE001 - log any failure, keep serving
      self.log.opt(exception=True).error(
        "{} {} failed", self.command, self.path
      )
      try:
        self.reply(500, b"server error", "text/plain")
      except OSError:
        pass

  def route(self) -> None:
    parts = urlsplit(self.path)
    path = unquote(parts.path)
    body = b""
    if self.command == "POST":
      length = int(self.headers.get("Content-Length") or 0)
      if length > GAME_LOG_MAX:
        self.reply(413, b"too large", "text/plain")
        self.note(413, "WARNING")
        return
      if length:
        body = self.rfile.read(length)
    if path in ("/", "/web", "/web/"):
      path = "/web/index.html"
    if path.startswith("/api/"):
      rules.refresh()
    if path.startswith("/web/"):
      self.static(path[len("/web/") :])
    elif path.startswith(CDN_PREFIX):
      self.cdn(path[len(CDN_PREFIX) :])
    elif path.startswith("/api/page/") and self.command == "GET":
      self.page(path.split("/")[3], parse_qs(parts.query))
    elif path.startswith("/api/gacha/result/") and self.command == "GET":
      self.gacha_result(path[len("/api/gacha/result/") :])
    elif path == "/api/user/create" and self.command == "POST":
      self.user_create()
    elif path == CLIENT_ERROR_PATH and self.command == "POST":
      self.client_error(body)
    elif path == GAME_LOG_PATH and self.command == "POST":
      self.game_log(body)
    elif (
      self.command == "POST"
      and path.startswith("/api/")
      and actions.known(path[len("/api/") :])
    ):
      self.run_action(path[len("/api/") :], body)
    else:
      self.reply(200, b"{}")
      self.note(200, "WARNING", unhandled="yes")

  do_GET = do_HEAD = do_POST = handle_any


class Server(ThreadingHTTPServer):
  site: Site

  def handle_error(
    self,
    request: socket.socket | tuple[bytes, socket.socket],
    client_address: Any,
  ) -> None:
    """Errors outside a request handler (the default prints to stderr)."""
    logger.bind(client="{}:{}".format(*client_address[:2])).opt(
      exception=True
    ).error("connection failed")


class TlsServer(Server):
  """Does the TLS handshake in the request thread, so a slow or failing client
  never blocks accepting the next connection."""

  def __init__(
    self,
    address: tuple[str, int],
    handler: type[BaseHTTPRequestHandler],
    context: ssl.SSLContext,
  ) -> None:
    super().__init__(address, handler)
    self.context = context

  def finish_request(
    self,
    request: socket.socket | tuple[bytes, socket.socket],
    client_address: Any,
  ) -> None:
    if not isinstance(request, socket.socket):
      return
    try:
      request = self.context.wrap_socket(request, server_side=True)
    except (ssl.SSLError, OSError) as e:
      logger.bind(client="{}:{}".format(*client_address[:2])).warning(
        "TLS handshake failed: {}", e
      )
      return
    super().finish_request(request, client_address)


def tls_context(cert: Path, key: Path) -> ssl.SSLContext:
  """TLS 1.2 or newer (Python's default) with our certificate (made by
  `cgls server certs`, valid for app.lost-stories.net and 192.168.250.1)."""
  context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
  context.load_cert_chain(cert, key)
  # HTTP/1.1 only: the game's bundle downloader would otherwise try HTTP/2.
  context.set_alpn_protocols(["http/1.1"])
  return context


def serve(
  *,
  config: Path,
  host: str | None = None,
  port: int | None = None,
  http: bool = False,
  log: Path | None = None,
) -> None:
  """Start the server with the settings from config (cli.py: serve)."""
  conf = settings.load(config)
  s, c = conf.server, conf.content
  host = host or s.host
  port = port or s.port
  tls = s.cert is not None and not http
  log = logs.setup(conf.logging, log)
  logger.info("config {}, log file {}", Path(config).resolve(), log or "none")
  if tls and s.cert is not None and s.key is not None:
    srv = TlsServer((host, port), Handler, tls_context(s.cert, s.key))
  else:
    srv = Server((host, port), Handler)
  db = database.open_database(conf.database.kind, conf.database.path)
  logger.info("database {} {}", conf.database.kind, conf.database.path)
  srv.site = Site(
    web_roots=c.web,
    master=c.master,
    kinds=model_kinds(c.web),
    addressables=c.addressables,
    filelist=c.filelist,
    raw_data=c.raw_data,
    store=db.accounts,
    fixed_user=conf.login.fixed_user,
    seed=partial(seed.minimal_account, master=c.master),
  )
  try:
    rules.configure(c.rules, c.master, db)
  except ValueError as e:
    raise SystemExit(f"broken rules:\n{e}") from None
  logger.info("default rules {}", c.rules)

  def build() -> None:
    training.configure(c.training, c.master)
    gacha.configure(c.master, c.gacha)
    battles.configure(c.battles, c.master)
    shop.configure(c.master)
    login.configure(c.master)
    cards.configure(c.master)
    kmf.configure(c.master)

  build()
  rules.on_change(build)
  quests.configure(c.quests)
  challenges.configure(c.quests)
  expedition.configure(c.quests, c.master)
  if not training.enabled():
    logger.warning("no training data ({}): rooms not offered", c.training)
  if not quests.enabled():
    logger.warning("no quest data ({}): no quests opened", c.quests)
  if not battles.enabled():
    logger.warning("no battle data ({}): no battles", c.battles)
  if not shop.enabled():
    logger.warning("no shop list in {}: no shop", c.master)
  logger.info(
    "listening on {}://{}:{}{}",
    "https" if tls else "http",
    host,
    port,
    " (fixed_user)" if srv.site.fixed_user else "",
  )
  try:
    srv.serve_forever()
  except KeyboardInterrupt:
    logger.info("stopped")
