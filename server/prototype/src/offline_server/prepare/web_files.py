"""Step web-files: every /web/ file of the game's host from the cache copies.

Writes <out>/web/<path> for each cached /web/ file (images, fonts, scripts,
anything) and appends to <out>/_manifest.tsv (path, bytes, created, the copy's
folder name). A path already in the manifest is written again only from a
newer cache entry. Only /web/ files are written, never /api/ answers (those
hold account data and stay in the cache copies). Query strings are never
written or printed. The server serves <out>/web after the web app.
"""

import csv
from pathlib import Path

from offline_server.prepare.webcache import MAX_BODY, Cache, decode, host_path

# Images are stored as they are; everything else may be compressed.
IMAGE_MAGIC = (b"RIFF", b"GIF8", b"\x89PNG", b"\xff\xd8\xff")


def body_of(cache: Cache, addr: int, size: int) -> bytes:
  raw = cache.read(addr, size)
  return raw if raw[:4] in IMAGE_MAGIC else decode(raw)


def copy(folder: Path, out: Path, label: str, known: dict[str, int]) -> None:
  """The /web/ files of one cache copy newer than the manifest's."""
  manifest = out / "_manifest.tsv"
  cache = Cache(folder)
  written = skipped = 0
  for url, created, sizes, addrs in cache.entries():
    path = host_path(url)
    if (
      path is None
      or not path.startswith("web/")
      or ".." in path.split("/")
      or not 0 < sizes[1] < MAX_BODY
    ):
      continue
    if known.get(path, -1) >= created:
      skipped += 1
      continue
    try:
      body = body_of(cache, addrs[1], sizes[1])
    except OSError:
      continue
    target = out.joinpath(*path.split("/"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    known[path] = created
    written += 1
    with open(manifest, "a", encoding="utf-8", newline="") as file:
      csv.writer(file, delimiter="\t", lineterminator="\n").writerow(
        [path, len(body), created, label]
      )
  print(f"  {label}: written {written}, skipped (older or same) {skipped}")


def main(copies: list[Path], out: Path) -> None:
  """copies: Cache folders, each named by the folder around it."""
  out.mkdir(parents=True, exist_ok=True)
  known: dict[str, int] = {}
  manifest = out / "_manifest.tsv"
  if manifest.is_file():
    with open(manifest, encoding="utf-8", newline="") as file:
      for row in csv.reader(file, delimiter="\t"):
        known[row[0]] = int(row[2])
  for folder in copies:
    copy(folder, out, folder.parent.name, known)
