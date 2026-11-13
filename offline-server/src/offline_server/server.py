"""Local stand-in for the game's web server (prototype).

Usage: offline-server [--config server.toml] [--host H] [--port P] [--http] [--log F]
Settings come from the TOML config (see server.toml); --host, --port and --log
override its [server] section, --http ignores its cert and key.
Binds to 127.0.0.1 unless host names another local address (for a test VM on
an internal switch). With cert and key it speaks HTTPS. Never contacts any
other host.
Serves:  /web/<path>         static files from the [content] web folders, in order
         /api/page/<Page>    one JSON object keyed by the requested model ids (value=a,b,c):
                             master lists replayed from master, `user` from the store for
                             the account in X-User-Identity (left out for a missing or
                             unknown id, so the client creates one; with [login]
                             always_user the default account instead), `gameUser` left
                             out, other user models as empty placeholders ([] for
                             collections, {} for models)
         /api/user/create    new account in the store (db), answered with its `user`
         /ab/release/latest/StandaloneWindows64/   the game's CDN root (GET and HEAD):
           catalog.hash, catalog.json, Json_catalog.*, Binary_catalog.*   from addressables
           filelist.json                                                  from filelist
           <any other path>                                               from raw_data
         everything else     answered with 200 {} and logged
Every request path (never headers, bodies, tokens or account ids) is logged through
loguru, so the real set of requests a client makes can be collected. With a log file
the same records are also written as JSON lines. Unknown files answer 404.
"""

import json
import mimetypes
import ssl
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from cyclopts import App
from loguru import logger

from offline_server import config as settings
from offline_server.store import Store, now

TYPES = {
  ".js": "application/javascript",
  ".html": "text/html; charset=utf-8",
  ".css": "text/css",
  ".json": "application/json; charset=utf-8",
  ".webp": "image/webp",
  ".hash": "text/plain",
}
# Account models the store owns. They are left out until they exist, because
# the client treats a present model as an existing account.
ACCOUNT_MODELS = {"user", "gameUser"}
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


def load_models(path):
  kinds = {}
  for line in Path(path).read_text(encoding="utf-8").splitlines()[1:]:
    cols = line.split("\t")
    if len(cols) >= 2:
      kinds[cols[0]] = cols[1]
  return kinds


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
    """Answer 200 with the envelope fields every API response carries."""
    data = {**data, "currentTime": now(), "resultCode": "success"}
    self.reply(200, json.dumps(data, ensure_ascii=False).encode("utf-8"))

  def reply(self, code, body, ctype="application/json; charset=utf-8"):
    self.send_response(code)
    self.send_header("Content-Type", ctype)
    self.send_header("Content-Length", str(len(body)))
    self.end_headers()
    if self.command != "HEAD":
      self.wfile.write(body)

  def note(self, code, **extra):
    path = urlsplit(self.path).path
    logger.bind(method=self.command, path=path, code=code, **extra).info(
      "{} {} -> {}", self.command, path, code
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
        logger.warning(
          "client closed the connection while sending {}", target.name
        )
    self.note(200, bytes=size)

  def not_found(self):
    self.reply(404, b"not found", "text/plain")
    self.note(404)

  def static(self, rel):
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

  def page(self, name, query):
    ids = [x for x in (query.get("value", [""])[0]).split(",") if x]
    store = self.server.store
    user = store.find_user(self.headers.get("X-User-Identity"))
    default = user is None and self.server.always_user
    if default:
      user = store.default_user()
    out, missing = {}, []
    for key in ids:
      master = self.server.master / (key + ".json")
      if master.is_file():
        out[key] = json.loads(master.read_text(encoding="utf-8"))
      elif key == "user":
        if user:
          out[key] = user
      elif key in ACCOUNT_MODELS:
        pass
      else:
        out[key] = [] if self.server.kinds.get(key) == "collection" else {}
        missing.append(key)
    self.reply_json(out)
    self.note(
      200,
      page=name,
      models=len(ids),
      placeholder=missing,
      account="default" if default else "known" if user else "none",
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

  def handle_any(self):
    parts = urlsplit(self.path)
    path = unquote(parts.path)
    if self.command == "POST":
      length = int(self.headers.get("Content-Length") or 0)
      if length:
        self.rfile.read(length)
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
    else:
      self.reply(200, b"{}")
      self.note(200, unhandled=True)

  do_GET = do_HEAD = do_POST = handle_any


class TlsServer(ThreadingHTTPServer):
  """Does the TLS handshake in the request thread, so a slow or failing client
  never blocks accepting the next connection."""

  def __init__(self, address, handler, context):
    super().__init__(address, handler)
    self.context = context

  def finish_request(self, request, client_address):
    try:
      request = self.context.wrap_socket(request, server_side=True)
    except (ssl.SSLError, OSError) as e:
      logger.warning("TLS handshake failed: {}", e)
      return
    super().finish_request(request, client_address)


def tls_context(cert, key):
  context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
  context.load_cert_chain(cert, key)
  # HTTP/1.1 only: the game's bundle downloader would otherwise try HTTP/2.
  context.set_alpn_protocols(["http/1.1"])
  return context


app = App(name="offline-server", help=__doc__)


@app.default
def serve(
  *,
  config: Path = Path("server.toml"),
  host: str | None = None,
  port: int | None = None,
  http: bool = False,
  log: Path | None = None,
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
      JSON lines request log, overrides [server] log.
  """
  conf = settings.load(config)
  s, c = conf.server, conf.content
  host = host or s.host
  port = port or s.port
  log = log or s.log
  tls = s.cert is not None and not http
  logger.remove()
  logger.add(
    sys.stderr, format="<green>{time:HH:mm:ss}</green> {level:<7} {message}"
  )
  if log:
    logger.add(log, serialize=True)
  if tls:
    srv = TlsServer((host, port), Handler, tls_context(s.cert, s.key))
  else:
    srv = ThreadingHTTPServer((host, port), Handler)
  srv.web_roots = c.web
  srv.master = c.master
  srv.kinds = load_models(c.models)
  srv.addressables = c.addressables
  srv.filelist = c.filelist
  srv.raw_data = c.raw_data
  srv.store = Store(s.db)
  srv.always_user = conf.login.always_user
  logger.info(
    "listening on {}://{}:{}{}",
    "https" if tls else "http",
    host,
    port,
    " (always_user)" if srv.always_user else "",
  )
  try:
    srv.serve_forever()
  except KeyboardInterrupt:
    logger.info("stopped")


if __name__ == "__main__":
  app()
