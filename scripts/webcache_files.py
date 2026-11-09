"""Extract every /web/ file of the game's web host from a copy of a Chromium blockfile cache.

Usage: python webcache_files.py <Cache folder> <out dir> <source label>   (needs webcache_extract.py beside it, brotli comes with the UnityPy venv)
Writes <out dir>/web/<path> for each cached /web/ file (images, fonts, scripts, anything) and
appends to <out dir>/_manifest.tsv (path, bytes, created, source label). If a path is already
in the manifest the newer cache entry wins. Only /web/ files are written, never /api/ responses
(those hold account data and stay in the raw cache copies). Query strings are never written
or printed. Run it on a copy of the Cache folder, not on the live one.
"""
import csv
import os
import sys

import webcache_extract as w

IMAGE_MAGIC = (b"RIFF", b"GIF8", b"\x89PNG", b"\xff\xd8\xff")


def body_of(cache, addrs, size):
    raw = cache.read(addrs[1], size)
    return raw if raw[:4] in IMAGE_MAGIC else w.decode(raw)


def main(folder, out, label):
    os.makedirs(out, exist_ok=True)
    manifest = os.path.join(out, "_manifest.tsv")
    known = {}
    if os.path.exists(manifest):
        with open(manifest, encoding="utf-8", newline="") as file:
            for row in csv.reader(file, delimiter="\t"):
                known[row[0]] = int(row[2])
    cache = w.Cache(folder)
    written = skipped = 0
    for url, created, sizes, addrs in cache.entries():
        clean = url.split("?")[0]
        if w.HOST not in clean:
            continue
        path = clean.split(w.HOST + "/", 1)[1]
        if not path.startswith("web/") or ".." in path.split("/") or not 0 < sizes[1] < 64 * 1024 * 1024:
            continue
        if known.get(path, -1) >= created:
            skipped += 1
            continue
        try:
            body = body_of(cache, addrs, sizes[1])
        except OSError:
            continue
        target = os.path.join(out, *path.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as file:
            file.write(body)
        known[path] = created
        written += 1
        with open(manifest, "a", encoding="utf-8", newline="") as file:
            csv.writer(file, delimiter="\t", lineterminator="\n").writerow([path, len(body), created, label])
    print(label, "written", written, "skipped (older or same)", skipped)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], sys.argv[2], sys.argv[3])
