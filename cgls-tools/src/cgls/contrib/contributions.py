"""Contributions: the folder for contributors and merging what they send back.

Commands:
  cgls contrib pack            the contributor folder (work/contrib), ready to zip: the script, its
                               README, the lock file if any, the list of the web data we have
                               (checksums only) and the newest game manifest (cgls contrib manifest)
  cgls contrib merge ZIP...    store each send-me.zip (deduplicated), then apply the store

The store, work/contributions/store/, holds every contribution once:
  quests/quests.json, chapters.json   by id; of two objects the one with more fields wins, then the newer
  lists/<name>.json                   every distinct entry of a game list (by content)
  web/<path>                          web app files, a web root for the server ([content] web)
  game/<area>/<path>                  game files; not served yet (the server reads the game folders)
  captures/<recording>-<checksum>/    masked recordings (split calls), once per content; cgls server
                                      quests, training and gacha read them like our own captures
  received.tsv                        one line per merged zip (date, file, checksum, script version, counts)
A file that arrives with other content than the stored one is kept as it was and reported.

Applying fills gaps and never overwrites, since a contribution may be older than our data: the
quest definitions are built again with the store (cgls server quests, which reads the store
itself; a contributed quest replaces ours only when it has more fields), and list entries whose
id the master list (work/webapp/master) lacks are added; cgls server webapp adds them again after
it rebuilt the master lists. The id is the first field unique in the list: <name>Id, id,
the first field, or the first two fields together. Entries that differ from ours under the same
id, and entries of lists without such an id, are listed in work/contributions/store/differs.tsv
for review.
"""
import datetime
import gzip
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any, cast

from cgls.contrib.collect_game_data import ACCOUNT_DATA, ACCOUNT_FIELD, digest, keep_largest, known_web_data
from cgls.paths import CONTRIB_STORE as STORE, OFFLINE, WEBAPP, WORK

CONTRIB = Path(__file__).resolve().parent
SCRIPT = CONTRIB / "collect_game_data.py"
README = CONTRIB / "README.txt"
LOCK = SCRIPT.with_name(SCRIPT.name + ".lock")
MASTER = WEBAPP / "master"
QUESTS = OFFLINE / "quests"
# Our web roots, as the server has them ([content] web).
WEB_ROOTS = [WEBAPP / "app" / "web", WORK / "fetched" / "web", WORK / "cache-web" / "web"]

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
    manifests = sorted(WORK.glob("game-manifest-*.tsv.gz"))
    out.mkdir(parents=True, exist_ok=True)
    # Older lists would sit next to the new ones; only files this command writes are removed.
    for old in [*out.glob("known-web-data-*.json.gz"), *out.glob("game-manifest-*.tsv.gz"), out / LOCK.name]:
        old.unlink(missing_ok=True)
    shutil.copy2(SCRIPT, out / SCRIPT.name)
    shutil.copy2(README, out / README.name)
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


def merge_zip(path: Path) -> None:
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    log = STORE / "received.tsv"
    if log.is_file() and checksum in log.read_text(encoding="utf-8"):
        print(f"{path.name}: already merged, skipped")
        return
    counts = {"web": 0, "game": 0, "list entries": 0, "quests": 0, "chapters": 0, "recordings": 0, "refused": 0}
    recordings: dict[str, dict[str, bytes]] = {}
    conflicts: list[str] = []
    with zipfile.ZipFile(path) as archive:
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


# Apply ------------------------------------------------------------------------------------------


def id_fields(name: str, entries: list[Any]) -> tuple[str, ...] | None:
    """The first fields unique across the entries: <name>Id, id, the first key, or the first two keys."""
    if not entries or not all(isinstance(e, dict) for e in entries):
        return None
    rows = cast(list[Json], entries)
    keys = list(rows[0])
    candidates: list[tuple[str, ...]] = [(name[:-4] + "Id",), ("id",)] + [tuple(keys[:n]) for n in (1, 2) if len(keys) >= n]
    for fields in candidates:
        values = [entry_key(r, fields) for r in rows]
        if all(f in r for r in rows for f in fields) and len(set(values)) == len(values):
            return fields
    return None


def entry_key(entry: Json, fields: tuple[str, ...]) -> str:
    return json.dumps([entry.get(f) for f in fields], ensure_ascii=False)


def apply_lists(master: Path = MASTER) -> None:
    """Add the stored list entries the master lists lack (also called by cgls server webapp)."""
    differs: list[str] = []
    for path in sorted((STORE / "lists").glob("*.json")):
        name = path.stem
        entries: list[Any] = load_json(path)
        target = master / f"{name}.json"
        current: list[Any] = load_json(target) if target.is_file() else []
        fields = id_fields(name, current or entries)
        if fields is None:
            have = {digest(e) for e in current}
            review = [e for e in entries if digest(e) not in have]
            differs += [f"{name}\t(no id)\t{digest(e)}" for e in review]
            print(f"  {name}: no id field, {len(review)} entries left for review")
            continue
        ours = {entry_key(cast(Json, e), fields): e for e in current}
        fresh: list[Any] = []
        for entry in entries:
            key = entry_key(cast(Json, entry), fields)
            if key not in ours:
                ours[key] = entry
                fresh.append(entry)
            elif ours[key] != entry:
                differs.append(f"{name}\t{'+'.join(fields)}\t{key}")
        if fresh:
            save_json(target, current + fresh)
        print(f"  {name}: {len(fresh)} added (by {'+'.join(fields)})")
    if differs:
        rows = "\n".join(sorted(set(differs)))
        (STORE / "differs.tsv").write_text(f"list\tid fields\tid\n{rows}\n", encoding="utf-8", newline="\n")
        print(f"  {len(set(differs))} entries differ from ours or have no id, not applied: {STORE / 'differs.tsv'}")


def apply() -> None:
    from cgls.server import quests

    if (STORE / "quests").is_dir() or (STORE / "captures").is_dir():
        print("quest definitions with the contributions:")
        quests.build(QUESTS)
    if (STORE / "lists").is_dir():
        print("master lists:")
        apply_lists()
    if (STORE / "web").is_dir():
        print(f"web files: served from {STORE / 'web'} ([content] web in server.toml)")
    if (STORE / "game").is_dir():
        print(f"game files: stored in {STORE / 'game'}, not served yet")


def merge(zips: list[Path]) -> None:
    for path in zips:
        merge_zip(path)
    apply()

