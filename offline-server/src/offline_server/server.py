"""Local stand-in for the game's web server (prototype).

Usage: offline-server --web <web dir> [--extra <web dir> ...] --master <master dir>
                      --models <models.tsv> [--addressables <dir>] [--filelist <file>]
                      [--raw-data <dir>] [--port 8080] [--log <file>]
Binds to 127.0.0.1 only. Never contacts any other host.
Serves:  /web/<path>         static files from --web, then each --extra
         /api/page/<Page>    one JSON object keyed by the requested model ids (value=a,b,c):
                             master lists replayed from --master, user models as empty
                             placeholders ([] for collections, {} for models)
         /api/user/create    fixed fake account with a snsUserId
         /ab/release/latest/StandaloneWindows64/   the game's CDN root (GET and HEAD):
           catalog.hash, catalog.json, Json_catalog.*, Binary_catalog.*   from --addressables
           filelist.json                                                  from --filelist
           <any other path>                                               from --raw-data
         everything else     answered with 200 {} and logged
Every request path (never headers, bodies or tokens) is logged through loguru, so the
real set of requests a client makes can be collected. With --log the same records are
also written to a file as JSON lines. Unknown files answer 404.
"""
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from cyclopts import App
from loguru import logger

TYPES = {".js": "application/javascript", ".html": "text/html; charset=utf-8", ".css": "text/css",
         ".json": "application/json; charset=utf-8", ".webp": "image/webp", ".hash": "text/plain"}
FAKE_USER = {"snsUserId": "100000001", "name": "Offline"}
CDN_PREFIX = "/ab/release/latest/StandaloneWindows64/"
CATALOG_FILES = {"catalog.hash", "catalog.json", "Json_catalog.hash", "Json_catalog.json",
                 "Binary_catalog.hash", "Binary_catalog.json"}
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
            "{} {} -> {}", self.command, path, code)

    def send_file(self, target):
        ctype = TYPES.get(target.suffix) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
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
                logger.warning("client closed the connection while sending {}", target.name)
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
        out, missing = {}, []
        for key in ids:
            master = self.server.master / (key + ".json")
            if master.is_file():
                out[key] = json.loads(master.read_text(encoding="utf-8"))
            elif key == "user":
                out[key] = {"snsUserId": FAKE_USER["snsUserId"]}
            else:
                out[key] = [] if self.server.kinds.get(key) == "collection" else {}
                missing.append(key)
        self.reply(200, json.dumps(out, ensure_ascii=False).encode("utf-8"))
        self.note(200, page=name, models=len(ids), placeholder=missing)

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
            self.static(path[len("/web/"):])
        elif path.startswith(CDN_PREFIX):
            self.cdn(path[len(CDN_PREFIX):])
        elif path.startswith("/api/page/") and self.command == "GET":
            self.page(path.split("/")[3], parse_qs(parts.query))
        elif path == "/api/user/create":
            self.reply(200, json.dumps({"user": FAKE_USER}).encode("utf-8"))
            self.note(200)
        else:
            self.reply(200, b"{}")
            self.note(200, unhandled=True)

    do_GET = do_HEAD = do_POST = handle_any


app = App(name="offline-server", help=__doc__)


@app.default
def serve(
    *,
    web: Path,
    master: Path,
    models: Path,
    extra: list[Path] | None = None,
    addressables: Path | None = None,
    filelist: Path | None = None,
    raw_data: Path | None = None,
    port: int = 8080,
    log: Path | None = None,
):
    logger.remove()
    logger.add(sys.stderr, format="<green>{time:HH:mm:ss}</green> {level:<7} {message}")
    if log:
        logger.add(log, serialize=True)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.web_roots = [web] + list(extra or [])
    srv.master = master
    srv.kinds = load_models(models)
    srv.addressables = addressables
    srv.filelist = filelist
    srv.raw_data = raw_data
    logger.info("listening on 127.0.0.1:{}", port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        logger.info("stopped")


if __name__ == "__main__":
    app()
