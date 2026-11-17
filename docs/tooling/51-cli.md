# Our CLI and scripts

- **All our analysis tools are one command, `cgls`**, from the project `cgls-tools/` (since 2026-11-13). It replaces the loose scripts in `scripts/`, which are removed (they stay in git history).
- A hatch and uv project with a `src` layout and a fixed version in `pyproject.toml` (0.1.0). Command line with **Cyclopts**.
- Every command only reads the game folders. Outputs go to `work/` (defaults) or `backup/`.
- Our server is a separate project, `offline-server/`.

## Setup and use

| Step | Command (from `<repo>`) |
|---|---|
| Create or update the environment | `cd cgls-tools` then `uv sync` (creates `cgls-tools\.venv`, ignored by git; `uv.lock` is tracked) |
| Run | `cgls-tools\.venv\Scripts\cgls.exe <group> <command>`, or `uv run --project cgls-tools cgls ...` |
| Help | `cgls --help`, `cgls <group> --help` |
| Version | `cgls --version`; raise `version` in `cgls-tools/pyproject.toml` for a release |

Run it from the project root: relative defaults such as `work/offline` are resolved there, or against `CGLS_ROOT` if that is set. The game locations are fixed in `cgls/paths.py`.

Dependencies: `cyclopts` 5.4, `UnityPy` 1.25.4, `Pillow` 13, `brotli` 1.2 (the versions already in use before, nothing new). Development: `basedpyright` 1.40.2 (since 2026-11-16, your OK).

**Type checking** (since 2026-11-16): `cgls-tools\.venv\Scripts\basedpyright` from `cgls-tools/`, strict, settings in `pyproject.toml`. Every function has types. UnityPy and brotli have no type information, so their objects are typed `Any` where our code receives them. Two folders have their own settings: `contrib/game_data/` is checked as Python 3.8 (the contributor script runs on other people's Python), and `contrib/capture/` finds mitmproxy in `tools/mitmproxy` (its HTTP classes read as unknown to Pyright, so that file switches off only the three unknown-type rules).

## Commands

The groups follow the sections of this book (since 2026-11-17): the game, translation, the server with its test VM, contributors, the backup. The source of each group is in `cgls-tools/src/cgls/<group>/`.

| Command | What it does | Default output |
|---|---|---|
| **game** | | |
| `cgls game catalog-index` | Maps every catalog bundle to its cache file | `work/index/bundles.tsv` |
| `cgls game textassets OUT BUNDLE...` | Writes every TextAsset of the given bundles (for example the prologue battle files) | `OUT/<name>.json` |
| `cgls game filelist` | Rebuilds the game's file list from the `.info` files in `raw_data` | `work/offline/filelist.json` |
| `cgls game affectors` | Affector code table and parameter positions (decompiled code in `work/src`) | `work/offline/affector_*.tsv` |
| `cgls game battle-ui` | Battle UI and Timeline classes | `work/offline/battle_ui_classes.tsv` |
| `cgls game strings` | Japanese string literals a player may see | `work/offline/code_japanese_strings.tsv` |
| **translation** | | |
| `cgls translation story-json [--filter]` | Copies the JSON bundles and extracts story and voice JSON | `work/story/json` |
| `cgls translation export` | Every story line with speaker and place | `work/story/lines.tsv` |
| `cgls translation fields` | Story command types and their fields | `work/offline/story_command_fields.tsv` |
| `cgls translation timeline` | Timeline tracks and caption lines in the prefab bundles | `work/offline/timeline_*.tsv` |
| `cgls translation caption-match` | Which caption lines also appear in the story JSON | `work/offline/caption_story_match.tsv` |
| `cgls translation image-sheets [GROUP...]` | Contact sheets of the web images (groups `jp`, `text`, `ttl`, `banner`, `number`, `btn`, `icon`, `bg`, `none`) | `work/image-review` |
| `cgls translation textures SPEC... [--out DIR]` | Texture list and contact sheets per bundle group | `work/bundle-textures` |
| `cgls translation voice SOUND` | Voice banks to FLAC, resumable (needs vgmstream in `tools/` and ffmpeg) | `work/voice` |
| **server** | | |
| `cgls server certs [--host NAME...]` | Local CA (made once, then reused) and a TLS certificate for our server, default name `app.lost-stories.net`. Uses the OpenSSL from Git for Windows with its own minimal config (the bundled default config has a broken `v3_ca` section). Server certificate valid 397 days (Chromium limit 398) | `work/certs/` (private): `cgls-ca.crt` (import in the VM only), `cgls-ca.key`, `server.crt`, `server.key` |
| `cgls server webapp` | Web app and game data lists from the live web cache (copied first). **Private output** | `work/webapp` |
| `cgls server web-files CACHE OUT LABEL` | Every `/web/` file from a copy of a Chromium cache | `OUT/web` |
| `cgls server quests` | Quest and chapter objects from cached server answers and the split captures (`--cache`, `--captures`; default all copies in `work/webcache-raw/` and all folders in `work/captures/`), no account fields | `work/offline/quests/` (`quests.json`, `quests.tsv`, `chapters.json`) |
| `cgls server training [--captures DIR...]` | Training rooms from split captures (only the room objects, no account data) and the card exp and growth tables from the web app's `CardUtil.js`, for our server ([Training](../../offline-server/docs/42-training.md)) | `work/offline/training.json` |
| `cgls server gacha [--captures DIR...]` | Gacha pools and rates from split captures of the rates popup (`gacha/probability`): per banner its pilots by rarity, its lotteries and its pick-up rate, the standard banner, and each pilot's bonus KMF (only card ids and rates are kept) ([Gacha](../../offline-server/docs/43-gacha.md)) | `work/offline/gacha.json` |
| `cgls server endpoints JS` | Endpoints, page models and native commands from a merged JS folder | `work/offline/*.tsv` |
| `cgls server events` | Expedition quest ids to story events, event map groups | `work/offline/expedition_events.tsv`, `event_map_groups.tsv` |
| `cgls server vm scripts`, `game`, `cert`, `bepinex`, `gpu-driver` | Push files into the Hyper-V test VM with `Copy-VMFile` (VM running, Hyper-V Administrators). Guest scripts are package data in `cgls/server/vm/guest/`. Details: [Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md#tooling) | Guest `C:\cgls-transfer\`, `C:\Games\codegeass\`; zips in `work/vm-transfer/` |
| **contrib** | | |
| `cgls contrib manifest [--out FILE]` | Path, size and SHA-256 of every game content file (personal folders left out), for the contributor script below. About 27 GB to read | `work/game-manifest-<date>.tsv.gz` |
| `cgls contrib pack`, `merge`, `apply` | The contributor folder, merging what contributors send: see [below](#contributor-package-cglscontribgame_datacollect_game_datapy-cgls-contrib) | `work/contrib/`, `work/contributions/store/` |
| **backup** | | |
| `cgls backup compare LISTING OUT` | Compares the three game folders with a `7z l -slt` listing of the full backup (size, CRC32) | `OUT` |
| `cgls backup supplement DIFF OUT` | Packs added and changed files into a supplement archive, tests it (needs 7z, game closed) | `OUT` |

## Checked on 2026-11-13

Command names as they were then (before the regrouping of 2026-11-17).

Every command was run into a scratch folder and compared with the output of the old script, except three that write private data, need minutes of decoding or change `backup/`.

| Result | Commands |
|---|---|
| Byte-identical output | `game catalog-index`, `game textassets`, `story export`, `story fields`, `story timeline`, `story caption-match`, `quests definitions`, `quests events`, `code affectors`, `code battle-ui`, `code strings`, `web endpoints` (5 of 6 tables) |
| Differs only because the data changed | `game filelist` (the new movie of the 2026-11-12 update), `web endpoints` `web_modules.tsv` (`ArenaDeck.js` fetched after the old run) |
| Ran without error | `web files`, `web image-sheets`, `media textures`, the listing parser of `backup compare` |
| Not run, only imported | `web extract`, `media voice`, `backup supplement` |

Dropped: `catalog_resolve.py`, `read_cri_prefab.py`, `wav_check.py` (one-off checks with fixed test paths, in git history).

## Capture export (`cgls/contrib/capture/export_capture.py`)

Not a `cgls` command: a mitmproxy script for contributors, run with their own mitmproxy as `mitmdump -q -nr <file>.flows -s export_capture.py --set export_dir=<folder>`. Writes request and answer bodies of `app.lost-stories.net/api/` calls, drops all headers and the chat, money, friend, guild and system calls, and masks account ids, player name and comment. Tested 2026-11-15 on `work/captures/training1.flows`: no header token, user id, player id, name or chat room id left in the export. Guide: [Capturing game data](../introduction/60-capturing-for-contributors.md).

## Contributor package (`cgls/contrib/game_data/collect_game_data.py`, `cgls contrib`)

**The contributor script** (2026-11-17; grew out of `collect_game_files.py` of 2026-11-16) is one standalone file with inline script metadata (PEP 723: Python ≥ 3.8, `brotli==1.2.1`), run as `uv run collect_game_data.py [--game DIR] [--manifest F] [--known F] [--cache DIR] [--out DIR] [--list-only] [--quick] [--no-files] [--no-cache]`. It finds the install folder in the DMM Game Player's `%APPDATA%\dmmgameplayer5\dmmgame.cnf` (`contents[productId=codegeass].detail.path`, verified 2026-11-17), and our lists next to itself. Two parts:

- **Game files** (standard library only): the three game folders against our manifest from `cgls contrib manifest`, as before. Which files count as game content is defined once, in the script (`included()`); `cgls contrib manifest` imports it.
- **Web cache** (needs brotli: 844 of 869 cached API answers are brotli, the rest gzip): a copy of `Vuplex.WebView\chromium-cache\Cache` only. Kept: `/web/` files by path and SHA-256; game lists of `api/page/` answers (dropped if the name matches `ACCOUNT_DATA`, now including `received…`, or the JSON holds an `ACCOUNT_FIELD`), entry by entry by a content checksum; quest and chapter objects by id and checksum, quests without the drifting `questDropLotteryInfoList`. Last check: items holding a text of the account's own `user`/`gameUser` (ids, name, comment) are left out.

- **Recordings** (2026-11-17, only with `--captures DIR`; in the README and both guides): every `*.flows` in DIR, read without mitmproxy (tnetstring records). Kept: the bodies of `app.lost-stories.net/api/` calls, as `captures/<recording>/NN_<call>.request.json` / `.response.json` like `export_capture.py`; never headers. Left out: chat, system, auth, account, password, integrate, DMM relink, SNS, subscriptions, `debug`, and the payment calls `money/order`, `money/dmm/`, `money/buy`, `money/cancel` (other `money/` calls kept, unlike `export_capture.py`). Masked: every `PERSON_KEYS` id wherever it appears, and `name`, `playerName`, `comment`, `guildName`, … in any object holding such an id (friends, guild members, rankings), plus `id` of the account objects; query parameters with such names. Last check as for the cache. Tested: on our five recordings identical to `export_capture.py` via mitmdump (313 files, with the new mask applied to the old export) plus `money/init`; no unmasked person field; the mask on the cached guild pages leaves only codes and game data (15 members); training and gacha built from the merged, masked recordings equal ours. `export_capture.py` stays as the capture guide's alternative way (stricter rules: it drops all `money/`, `friend/`, `guild/` calls).

Output: `report.txt` (plain words), `report.tsv` (game files), `send-me.zip` (`game/<area>/…`, `web/…`, `lists/<name>.json`, `quests/quests.json`, `quests/chapters.json`, `captures/<recording>/…`). The cache reader, the account rules and the quest collector live in this script; `cgls server webapp`, `cgls server web-files` and `cgls server quests` import them, so both sides use the same rules. Contributor README: `cgls/contrib/README.txt`; guide: [Sharing game data](../introduction/61-sharing-game-files.md).

| Command | What it does | Output |
|---|---|---|
| `cgls contrib pack [--out DIR]` | The contributor folder, ready to zip: script, README, lock file if there is one, `known-web-data-<date>.json.gz` (checksums of our web files, master list entries, quests, chapters; no content) and the newest `work/game-manifest-*.tsv.gz` if there is one. Replaces older lists in the folder | `work/contrib/` |
| `cgls contrib merge ZIP...` | Stores each `send-me.zip` once (by checksum) in `work/contributions/store/`, deduplicated: quests and chapters by id (more fields wins), list entries by content, web and game files by path (a differing second version is kept out and reported); recordings once per content in `captures/<recording>-<checksum>/`, which `cgls server quests`, `training` and `gacha` read by default; paths that escape the folder are refused; then `apply` | `work/contributions/store/` (`received.tsv`) |
| `cgls contrib apply` | Fills gaps, never overwrites: rebuilds the quest definitions with the store (a contributed quest replaces ours only with more fields); adds list entries whose id `work/webapp/master` lacks (id = `<name>Id`, `id`, first key or first two keys, whichever is unique); differing entries and lists without an id go to `differs.tsv` for review. Run again after `cgls server webapp` | `work/offline/quests/`, `work/webapp/master/` |

The server serves contributed web files from `work/contributions/store/web` (last `[content] web` folder). Contributed game files are stored but **not served yet**: the server reads downloads only from the game folders. **Snapshot lists:** some page lists hold the state of a moment (`eventList`, `charaBirthdayLoginBonusList`, `loginBonusList`, `viewIconList`), so merging adds their history; the client probably filters by date (unverified).

Tested 2026-11-17: on the four own cache copies the script finds 0 new quests and 5 to 33 list entries and web files that differ from our snapshot (real: newer or older versions); with a list missing 5 quests, 1 chapter, 2 web files and 3 list entries it finds exactly those in addition; no account field or own account text in any of the six outputs; game files on a fake tree with a fake DMM settings file (added, changed, missing; no cookies, logs or `__info` packed; output in a game folder refused); merge of four outputs into a scratch copy (same zip twice skipped, conflict reported, `../` path refused, `loginBonusList` keyed by `pattern`+`day`); without brotli the web cache is skipped with a hint. Real run 2026-11-17 against our own game folders with the manifest of the same day (77,660 files, 29.45 GB, unpatched game): 0 added, 0 changed, 0 missing.

## Later

- **Textual TUI** on top of the CLI (your decision 2026-11-06, not installed, needs your OK).
- **Translation commands** (export for the translator, import, glossary from the master data) belong here when translation work starts.

## Our server (`offline-server/`)

A separate hatch and uv project (Python prototype). Its commands, environments and code style are explained where they are set: `offline-server/pyproject.toml` (commands, at the top), `hatch.toml` and `ruff.toml`. The most used, from `offline-server/`:

| Command | What it does |
|---|---|
| `hatch run offline-server` | Start the server with `server.toml` |
| `hatch run python -m unittest discover tests` | The tests |
| `hatch fmt` | Lint with fixes, then format |
| `hatch run basedpyright` | Type check (strict) |

Its documentation (the server specification and design) is in [`offline-server/docs/`](../../offline-server/docs/README.md); certificates come from `cgls server certs`.
