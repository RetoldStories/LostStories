"""Local stand-in for the game's web server (prototype).

Usage: offline-server [--config server.toml] [--host H] [--port P] [--http] [--log F]
                      [--reset-fixed-user]
Settings come from the TOML config (see server.toml); --host, --port and --log
override its [server] section, --http ignores its cert and key.
--reset-fixed-user deletes the fixed account, so it is made again from seed.py.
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
         /api/user/create    new account in the store (db), answered with its `user`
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
import ssl
import time
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from cyclopts import App
from loguru import logger

from offline_server import (
  actions,
  deck,  # noqa: F401 (registers the deck actions)
  gacha,
  logs,
  money,  # noqa: F401 (registers money/init)
  presents,
  seed,
  training,
)
from offline_server import config as settings
from offline_server.store import FIXED_SNS_USER_ID, Store, now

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
PAGE_ALWAYS = {"MyPage": ["gameUser"]}
# Page fields that are not models (seen in the capture), answered empty for
# now (your decision, 2026-11-15). MyPage's login bonus fields (loginBonusList,
# loginBonusTotalList, loginBonusPeriod and the other *LoginBonus*List) are
# left out: the client opens a bonus popup for any such list present, even an
# empty one, and that popup cannot render without days (black screen, VM test
# 2026-11-15). The real server leaves out the bonuses that are not due.
PAGE_EXTRAS = {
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
}


def is_account_model(key):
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


def load_models(path):
  kinds = {}
  for line in Path(path).read_text(encoding="utf-8").splitlines()[1:]:
    cols = line.split("\t")
    if len(cols) >= 2:
      kinds[cols[0]] = cols[1]
  return kinds


def unescape(text):
  """Undo the plugin's escaping of backslash, tab and line breaks."""
  out, chars = [], iter(text)
  for c in chars:
    if c == "\\":
      n = next(chars, "")
      c = UNESCAPES.get(n, "\\" + n)
    out.append(c)
  return "".join(out)


def inside(root, rel):
  """Resolve rel below root, or None if it escapes the folder or is not a file."""
  target = (root / rel).resolve()
  if root.resolve() in target.parents and target.is_file():
    return target
  return None


class Handler(BaseHTTPRequestHandler):
  server_version = "offline-stub"

  def log_message(self, fmt, *args):
    pass

  def reply_json(self, data):
    """Answer 200 with the envelope fields every API response carries,
    first, as the real server does."""
    data = {"resultCode": "success", "currentTime": now(), **data}
    self.reply(200, json.dumps(data, ensure_ascii=False).encode("utf-8"))

  def run_action(self, name, body):
    """A registered action (actions.py) for the account in X-User-Identity."""
    store = self.server.store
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
      body = json.dumps(e.answer(), ensure_ascii=False).encode("utf-8")
      self.reply(actions.ERROR_STATUS, body)
      self.note(actions.ERROR_STATUS, "WARNING", action=name, error=e.title)
      return
    self.reply_json(answer)
    self.note(200, action=name, changed=",".join(answer) or "-")

  def reply(self, code, body, ctype="application/json; charset=utf-8"):
    self.send_response(code)
    self.send_header("Content-Type", ctype)
    self.send_header("Content-Length", str(len(body)))
    self.end_headers()
    if self.command != "HEAD":
      self.wfile.write(body)

  def note(self, code, level="INFO", **extra):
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

  def send_file(self, target):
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

  def not_found(self):
    self.reply(404, b"not found", "text/plain")
    self.note(404, "WARNING")

  def static(self, rel):
    rel = gacha.web_alias(rel)
    for root in self.server.web_roots:
      target = inside(root, rel)
      if target:
        self.send_file(target)
        return
    self.not_found()

  def cdn(self, rel):
    srv = self.server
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

  def account(self):
    """(snsUserId, user) of this request: the fixed account with [login]
    fixed_user, else the one in X-User-Identity (user None if unknown)."""
    store = self.server.store
    if self.server.fixed_user:
      user = store.fixed_user(self.server.seed)
      return user["snsUserId"], user
    sns_user_id = self.headers.get("X-User-Identity")
    return sns_user_id, store.find_user(sns_user_id)

  def account_model(self, sns_user_id, user, key):
    """An account model from the store; None to leave it out."""
    store = self.server.store
    collection = self.server.kinds.get(key) == "collection"
    if user is None:
      return None if key in ACCOUNT_MODELS else [] if collection else {}
    if key == "user":
      return user
    if collection:
      return store.load_rows(sns_user_id, key)
    obj = store.load_object(sns_user_id, key)
    if obj is None and key in ACCOUNT_MODELS:
      return None
    return obj or {}

  def page(self, name, query):
    ids = [x for x in (query.get("value", [""])[0]).split(",") if x]
    sns_user_id, user = self.account()
    if user is not None and "userTrainingList" in ids:
      actions.apply(self.server.store, user, training.refresh)
    out, missing = {}, []
    for key in dict.fromkeys(ids + PAGE_ALWAYS.get(name, [])):
      master = self.server.master / (key + ".json")
      if master.is_file():
        out[key] = json.loads(master.read_text(encoding="utf-8"))
      elif is_account_model(key):
        value = self.account_model(sns_user_id, user, key)
        if value is not None:
          out[key] = value
      else:
        out[key] = [] if self.server.kinds.get(key) == "collection" else {}
        missing.append(key)
    for key, value in PAGE_EXTRAS.get(name, {}).items():
      out.setdefault(key, json.loads(json.dumps(value)))
    # Page fields that depend on the account (they replace PAGE_EXTRAS).
    rows = partial(self.server.store.load_rows, sns_user_id)
    rows = rows if user else lambda m: []
    for hook in (gacha.page_fields, presents.page_fields):
      out.update(hook(name, rows))
    self.reply_json(out)
    self.note(
      200,
      account="fixed"
      if self.server.fixed_user
      else "known"
      if user
      else "none",
      models=len(ids),
      placeholders=len(missing),
    )

  def user_create(self):
    headers = self.headers
    user = self.server.store.create_user(
      viewer_id=headers.get("X-Viewer-Identity"),
      platform=headers.get("X-PlatForm", ""),
      model=headers.get("X-Client-Model-Name", ""),
      os=headers.get("X-Client-OS-Ver", ""),
    )
    self.reply_json({"user": user})
    self.note(200, account="created")

  def client_error(self, body):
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

  def game_log(self, body):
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

  def handle(self):
    """Also notes connections that end without a request, e.g. a client
    that rejected our certificate after the TLS handshake."""
    self.requests = 0
    super().handle()
    if not self.requests:
      logger.bind(client="{}:{}".format(*self.client_address[:2])).debug(
        "connection closed without a request"
      )

  def handle_any(self):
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

  def route(self):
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
    if path.startswith("/web/"):
      self.static(path[len("/web/") :])
    elif path.startswith(CDN_PREFIX):
      self.cdn(path[len(CDN_PREFIX) :])
    elif path.startswith("/api/page/") and self.command == "GET":
      self.page(path.split("/")[3], parse_qs(parts.query))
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
  def handle_error(self, request, client_address):
    """Errors outside a request handler (the default prints to stderr)."""
    logger.bind(client="{}:{}".format(*client_address[:2])).opt(
      exception=True
    ).error("connection failed")


class TlsServer(Server):
  """Does the TLS handshake in the request thread, so a slow or failing client
  never blocks accepting the next connection."""

  def __init__(self, address, handler, context):
    super().__init__(address, handler)
    self.context = context

  def finish_request(self, request, client_address):
    try:
      request = self.context.wrap_socket(request, server_side=True)
    except (ssl.SSLError, OSError) as e:
      logger.bind(client="{}:{}".format(*client_address[:2])).warning(
        "TLS handshake failed: {}", e
      )
      return
    super().finish_request(request, client_address)


def tls_context(cert, key):
  """TLS 1.2 or newer (Python's default) with our certificate (made by
  `cgls server certs`, valid for app.lost-stories.net and 192.168.250.1)."""
  context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
  context.load_cert_chain(cert, key)
  # HTTP/1.1 only: the game's bundle downloader would otherwise try HTTP/2.
  context.set_alpn_protocols(["http/1.1"])
  return context


# Only the first docstring line: the rest documents the module for readers.
app = App(name="offline-server", help=__doc__.splitlines()[0])


@app.default
def serve(
  *,
  config: Path = Path("server.toml"),
  host: str | None = None,
  port: int | None = None,
  http: bool = False,
  log: Path | None = None,
  reset_fixed_user: bool = False,
):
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
      Delete the fixed account first, so it is made again from seed.py.
  """
  conf = settings.load(config)
  s, c = conf.server, conf.content
  host = host or s.host
  port = port or s.port
  tls = s.cert is not None and not http
  log = logs.setup(conf.logging, log)
  logger.info("config {}, log file {}", Path(config).resolve(), log or "none")
  if tls:
    srv = TlsServer((host, port), Handler, tls_context(s.cert, s.key))
  else:
    srv = Server((host, port), Handler)
  srv.web_roots = c.web
  srv.master = c.master
  srv.kinds = load_models(c.models)
  srv.addressables = c.addressables
  srv.filelist = c.filelist
  srv.raw_data = c.raw_data
  srv.store = Store(s.db)
  srv.fixed_user = conf.login.fixed_user
  srv.seed = partial(seed.minimal_account, master=c.master)
  training.configure(c.training, c.master)
  gacha.configure(c.master, c.gacha)
  if not training.enabled():
    logger.warning("no training data ({}): rooms not offered", c.training)
  if reset_fixed_user:
    srv.store.delete_account(FIXED_SNS_USER_ID)
    logger.info("fixed account deleted, it is made again on first use")
  logger.info(
    "listening on {}://{}:{}{}",
    "https" if tls else "http",
    host,
    port,
    " (fixed_user)" if srv.fixed_user else "",
  )
  try:
    srv.serve_forever()
  except KeyboardInterrupt:
    logger.info("stopped")


if __name__ == "__main__":
  app()
