"""Contributions: the folder for contributors and merging what they send back.

Commands:
  cgls contrib pack            the contributor folder (data/outbox/contrib-package), ready to zip: the script, its
                               README, the guided setup.ps1, the lock file if any, the list of the web data we have
                               (checksums only) and the newest game manifest (cgls contrib manifest)
  cgls contrib merge ZIP...    store each send-me.zip (deduplicated), after checking its game files against its
                               report.tsv (sizes, checksums, CRC); a package that fails is refused whole

The store, data/sources/contributions/store/, holds every contribution once:
  quests/quests.json, chapters.json   by id; of two objects the one with more fields wins, then the newer
  lists/<name>.json                   every distinct entry of a game list (by content)
  web/<path>                          web app files, a web root for the server ([content] web)
  game/<area>/<path>                  game files; not served yet (the server reads the game folders)
  captures/<recording>-<checksum>/    masked recordings (split calls), once per content
  received.tsv                        one line per merged zip (date, file, checksum, script version, counts)
A file that arrives with other content than the stored one is kept as it was and reported.

The offline server uses the store ([prepare] contributions in its server.toml): offline-server
prepare reads the quests, recordings and list entries from it, filling gaps and never
overwriting, since a contribution may be older than our data (offline_server/prepare/lists.py);
it serves the web files from it.
"""
import csv
import datetime
import gzip
import hashlib
import io
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any, cast

from collect_game_data import ACCOUNT_DATA, ACCOUNT_FIELD, digest, keep_largest, known_web_data
from cgls.paths import CONTRIB_STORE as STORE, GAME_DATA, MANIFESTS, ROOT, WEB_CACHE_FILES, WEB_FETCHED, WEBAPP

# The contributor program is a standalone folder, not part of the tools package.
CONTRIB = ROOT / "contrib"
SCRIPT = CONTRIB / "collect_game_data.py"
README = CONTRIB / "README.txt"
SETUP = CONTRIB / "setup.ps1"
LOCK = SCRIPT.with_name(SCRIPT.name + ".lock")
MASTER = WEBAPP / "master"
QUESTS = GAME_DATA / "quests"
# Our web roots, as the server has them ([content] web).
WEB_ROOTS = [WEBAPP / "app" / "web", WEB_FETCHED / "web", WEB_CACHE_FILES / "web"]

type Json = dict[str, Any]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8", newline="\n")


# Pack -------------------------------------------------------------------------------------------


def master_lists() -> dict[str, list[Any]]:
    return {p.stem: load_json(p) for p in sorted(MASTER.glob("*.json")) if not p.stem.startswith("_")}


def pack(out: Path) -> None:
    """Write the contributor folder: everything a contributor needs, ready to zip."""
    today = datetime.date.today().isoformat()
    quests: dict[int, Json] = {int(k): v for k, v in load_json(QUESTS / "quests.json").items()}
    chapters: dict[int, Json] = {int(k): v for k, v in load_json(QUESTS / "chapters.json").items()}
    roots = [r for r in WEB_ROOTS + [STORE / "web"] if r.is_dir()]
    known = known_web_data(roots, master_lists(), quests, chapters)
    manifests = sorted(MANIFESTS.glob("game-manifest-*.tsv.gz"))
    out.mkdir(parents=True, exist_ok=True)
    # Older lists would sit next to the new ones; only files this command writes are removed.
    for old in [*out.glob("known-web-data-*.json.gz"), *out.glob("game-manifest-*.tsv.gz"), out / LOCK.name]:
        old.unlink(missing_ok=True)
    shutil.copy2(SCRIPT, out / SCRIPT.name)
    shutil.copy2(README, out / README.name)
    shutil.copy2(SETUP, out / SETUP.name)
    if LOCK.is_file():
        shutil.copy2(LOCK, out / LOCK.name)
    (out / f"known-web-data-{today}.json.gz").write_bytes(gzip.compress(json.dumps(known).encode("utf-8"), mtime=0))
    if manifests:
        shutil.copy2(manifests[-1], out / manifests[-1].name)
    print(f"web files {len(known['web'])}, lists {len(known['lists'])}, quests {len(quests)}, chapters {len(chapters)}")
    print(f"game manifest: {manifests[-1].name if manifests else 'none (run cgls contrib manifest): game files are not compared'}")
    print(f"lock file: {'yes' if LOCK.is_file() else 'none (uv lock --script): uv resolves brotli itself'}")
    print(f"wrote {out}: zip this folder for contributors")


# Merge ------------------------------------------------------------------------------------------


def safe_name(name: str) -> bool:
    parts = name.split("/")
    return not name.startswith("/") and ":" not in name and ".." not in parts and "" not in parts


def store_file(target: Path, body: bytes, conflicts: list[str]) -> bool:
    """Store a file once; True if it was new."""
    if target.is_file():
        if target.read_bytes() != body:
            conflicts.append(target.relative_to(STORE).as_posix())
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    return True


class PackageError(ValueError):
    """The zip does not match its own report.tsv."""


REPORT_COLUMNS = ("status", "area", "path", "size", "sha256")
PROGRESS_EVERY = 5000


def verify_zip(archive: zipfile.ZipFile) -> int:
    """Check the game files against report.tsv; return how many were verified.

    Every `added` or `changed` row needs its file at game/<area>/<path> with the reported size and SHA-256 (reading
    it also tests the CRC), and the zip may hold no game file without a row. `missing` rows are files the contributor
    lacks and are not in the zip. Raises PackageError naming the first problems.
    """
    if "report.tsv" not in archive.namelist():
        raise PackageError("report.tsv is missing (a package from the script's 0.2.0 or later has it)")
    reader = csv.DictReader(io.StringIO(archive.read("report.tsv").decode("utf-8"), newline=""), delimiter="\t")
    if tuple(reader.fieldnames or ()) != REPORT_COLUMNS:
        raise PackageError(f"report.tsv columns must be {', '.join(REPORT_COLUMNS)}")
    sizes = {info.filename: info.file_size for info in archive.infolist()}
    problems: list[str] = []
    expected: set[str] = set()
    for done, row in enumerate(reader, 1):
        if row["status"] == "missing":
            continue
        name = f"game/{row['area']}/{row['path']}"
        expected.add(name)
        if name not in sizes:
            problems.append(f"not in the zip: {name}")
            continue
        if sizes[name] != int(row["size"]):
            problems.append(f"size {sizes[name]}, report {row['size']}: {name}")
            continue
        checksum = hashlib.sha256()
        try:
            with archive.open(name) as file:
                while chunk := file.read(1 << 20):
                    checksum.update(chunk)
        except zipfile.BadZipFile:
            problems.append(f"CRC error: {name}")
            continue
        if checksum.hexdigest() != row["sha256"]:
            problems.append(f"checksum differs from the report: {name}")
        if done % PROGRESS_EVERY == 0:
            print(f"  verified {done} report rows ...", flush=True)
    problems += [f"not in the report: {name}" for name in sizes if name.startswith("game/") and name not in expected]
    if problems:
        shown = "\n  ".join(problems[:5])
        raise PackageError(f"{len(problems)} problem(s), first:\n  {shown}")
    return len(expected)


def merge_zip(path: Path, verify: bool = True) -> None:
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    log = STORE / "received.tsv"
    if log.is_file() and checksum in log.read_text(encoding="utf-8"):
        print(f"{path.name}: already merged, skipped")
        return
    counts = {"web": 0, "game": 0, "list entries": 0, "quests": 0, "chapters": 0, "recordings": 0, "refused": 0}
    recordings: dict[str, dict[str, bytes]] = {}
    conflicts: list[str] = []
    with zipfile.ZipFile(path) as archive:
        if verify:
            try:
                print(f"{path.name}: verified {verify_zip(archive)} game files against report.tsv")
            except PackageError as error:
                print(f"{path.name}: refused, nothing stored: {error}")
                return
        # The script's version (about.json since 0.1.0; packages without it are older).
        about = cast(Json, json.loads(archive.read("about.json"))) if "about.json" in archive.namelist() else {}
        version = str(about.get("version", "unknown"))
        for name in archive.namelist():
            if name.endswith("/") or name in ("report.txt", "report.tsv", "about.json"):
                continue
            if not safe_name(name):
                counts["refused"] += 1
                continue
            body = archive.read(name)
            top = name.split("/")[0]
            if top == "captures" and name.count("/") == 2:
                _, recording, file = name.split("/")
                recordings.setdefault(recording, {})[file] = body
            elif top in ("web", "game"):
                counts[top] += store_file(STORE / name, body, conflicts)
            elif top == "lists" and name.endswith(".json"):
                list_name = name[len("lists/"):-len(".json")]
                entries: list[Any] = json.loads(body)
                # The contributor's script already dropped account data; check again.
                if ACCOUNT_DATA.match(list_name) or ACCOUNT_FIELD.search(json.dumps(entries)):
                    counts["refused"] += 1
                    continue
                target = STORE / "lists" / f"{list_name}.json"
                stored: list[Any] = load_json(target) if target.is_file() else []
                have = {digest(e) for e in stored}
                fresh = [e for e in entries if digest(e) not in have]
                counts["list entries"] += len(fresh)
                save_json(target, stored + fresh)
            elif name in ("quests/quests.json", "quests/chapters.json"):
                kind = "quests" if name.endswith("quests.json") else "chapters"
                target = STORE / name
                stored_objects = cast(dict[str, Json], load_json(target) if target.is_file() else {})
                found: dict[int, Json] = {int(k): v for k, v in stored_objects.items()}
                for key, obj in cast(dict[str, Json], json.loads(body)).items():
                    before = found.get(int(key))
                    keep_largest(found, int(key), obj)
                    counts[kind] += found[int(key)] is not before
                save_json(target, {str(k): v for k, v in sorted(found.items())})
            else:
                counts["refused"] += 1
    for recording, files in sorted(recordings.items()):
        content = hashlib.sha256(b"".join(n.encode() + b"\0" + files[n] for n in sorted(files))).hexdigest()
        target = STORE / "captures" / f"{recording}-{content[:8]}"
        if target.is_dir():
            continue
        target.mkdir(parents=True)
        for file, data in files.items():
            (target / file).write_bytes(data)
        counts["recordings"] += 1
    STORE.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8", newline="\n") as file:
        if file.tell() == 0:
            file.write("merged\tfile\tsha256\tversion\t" + "\t".join(counts) + "\tconflicts\n")
        file.write("\t".join([datetime.date.today().isoformat(), path.name, checksum, version, *map(str, counts.values()), str(len(conflicts))]) + "\n")
    print(f"{path.name} (collect_game_data {version}): " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for conflict in conflicts:
        print(f"  differs from the stored file, kept the stored one: {conflict}")


def merge(zips: list[Path], verify: bool = True) -> None:
    for path in zips:
        merge_zip(path, verify)
    print("stored in", STORE, "- run `hatch run server:offline-server prepare` to use them")
