"""Step webapp: the web app and the game data lists from the cache copies.

Writes the web app's code and layouts (/web/ files ending .js, .html, .json,
.css) into the first web folder of [content] web, and the lists of the page
answers (/api/page/) into [content] master, one <list>.json each, plus
_pages.json (which pages carry which list). Of every file and list the
newest cached version wins, across all copies. Lists holding account data
are dropped before anything is written; query strings are never written or
printed. Afterwards the list entries contributors sent are added again
(lists.py), since the lists were written from scratch.
"""

import collections
import json
from pathlib import Path
from typing import Any, cast

from offline_server.prepare import lists
from offline_server.prepare.webcache import (
  ACCOUNT_DATA,
  ACCOUNT_FIELD,
  MAX_BODY,
  Cache,
  decode,
  host_path,
)

APP_FILES = (".js", ".html", ".json", ".css")


def main(
  copies: list[Path], app: Path, master: Path, store: Path | None
) -> None:
  """copies: Cache folders; app: the web app folder (the server's /web/)."""
  newest_file: dict[str, tuple[int, bytes]] = {}
  newest_list: dict[str, tuple[int, list[Any]]] = {}
  list_pages: collections.defaultdict[str, set[str]] = collections.defaultdict(
    set
  )
  pages: collections.Counter[str] = collections.Counter()
  dropped = 0
  for folder in copies:
    cache = Cache(folder)
    for url, created, sizes, addrs in cache.entries():
      path = host_path(url)
      if path is None or not 0 < sizes[1] < MAX_BODY:
        continue
      is_app = path.startswith("web/") and path.endswith(APP_FILES)
      if not is_app and not path.startswith("api/page/"):
        continue
      try:
        body = decode(cache.read(addrs[1], sizes[1]))
      except OSError:
        continue
      if is_app:
        if (
          ".." not in path.split("/")
          and created > newest_file.get(path, (0, b""))[0]
        ):
          newest_file[path] = (created, body)
        continue
      page = path.split("/")[2]
      pages[page] += 1
      try:
        data = cast(dict[str, Any], json.loads(body))
      except ValueError:
        continue
      for key, value in data.items():
        if ACCOUNT_DATA.match(key) or (
          isinstance(value, list) and ACCOUNT_FIELD.search(json.dumps(value))
        ):
          dropped += 1
        elif isinstance(value, list) and value:
          list_pages[key].add(page)
          if key not in newest_list or created > newest_list[key][0]:
            newest_list[key] = (created, cast(list[Any], value))
  for path, (_, body) in newest_file.items():
    target = app.joinpath(*path.split("/")[1:])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
  master.mkdir(parents=True, exist_ok=True)
  for key, (_, value) in newest_list.items():
    with open(master / f"{key}.json", "w", encoding="utf-8") as out:
      json.dump(value, out, ensure_ascii=False)
  with open(master / "_pages.json", "w", encoding="utf-8") as out:
    json.dump(
      {key: sorted(value) for key, value in list_pages.items()},
      out,
      ensure_ascii=False,
      indent=0,
    )
  print(
    f"  {len(copies)} cache copies: app files {len(newest_file)},"
    f" master lists {len(newest_list)}, account fields dropped {dropped}"
  )
  print(f"  api responses per page: {pages.most_common()}")
  if store is not None and (store / "lists").is_dir():
    print("  contributed list entries:")
    lists.apply(store, master)
