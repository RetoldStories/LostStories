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

**Type checking** (since 2026-11-16): `cgls-tools\.venv\Scripts\basedpyright` from `cgls-tools/`, strict, settings in `pyproject.toml`. Every function has types. UnityPy and brotli have no type information, so their objects are typed `Any` where our code receives them. Two folders have their own settings: `contrib/` is checked as Python 3.8 (the contributor script runs on other people's Python), and `capture/` finds mitmproxy in `tools/mitmproxy` (its HTTP classes read as unknown to Pyright, so that file switches off only the three unknown-type rules).

## Commands

| Command | What it does | Default output |
|---|---|---|
| **game** | | |
| `cgls game catalog-index` | Maps every catalog bundle to its cache file | `work/index/bundles.tsv` |
| `cgls game extract-json [--filter]` | Copies the JSON bundles and extracts story and voice JSON | `work/story/json` |
| `cgls game textassets OUT BUNDLE...` | Writes every TextAsset of the given bundles (for example the prologue battle files) | `OUT/<name>.json` |
| `cgls game filelist` | Rebuilds the game's file list from the `.info` files in `raw_data` | `work/offline/filelist.json` |
| **backup** | | |
| `cgls backup compare LISTING OUT` | Compares the three game folders with a `7z l -slt` listing of the full backup (size, CRC32) | `OUT` |
| `cgls backup manifest [--out FILE]` | Path, size and SHA-256 of every game content file (personal folders left out), for the contributor script below. About 27 GB to read | `work/game-manifest-<date>.tsv.gz` |
| `cgls backup supplement DIFF OUT` | Packs added and changed files into a supplement archive, tests it (needs 7z, game closed) | `OUT` |
| **story** | | |
| `cgls story export` | Every story line with speaker and place | `work/story/lines.tsv` |
| `cgls story fields` | Story command types and their fields | `work/offline/story_command_fields.tsv` |
| `cgls story timeline` | Timeline tracks and caption lines in the prefab bundles | `work/offline/timeline_*.tsv` |
| `cgls story caption-match` | Which caption lines also appear in the story JSON | `work/offline/caption_story_match.tsv` |
| **web** | | |
| `cgls web extract` | Web app and game data lists from the live web cache (copied first). **Private output** | `work/webapp` |
| `cgls web files CACHE OUT LABEL` | Every `/web/` file from a copy of a Chromium cache | `OUT/web` |
| `cgls web endpoints JS` | Endpoints, page models and native commands from a merged JS folder | `work/offline/*.tsv` |
| `cgls web image-sheets [GROUP...]` | Contact sheets of the web images (groups `jp`, `text`, `ttl`, `banner`, `number`, `btn`, `icon`, `bg`, `none`) | `work/image-review` |
| **quests** | | |
| `cgls quests definitions` | Quest and chapter objects from cached server answers and the split captures (`--cache`, `--captures`; default all copies in `work/webcache-raw/` and all folders in `work/captures/`), no account fields | `work/offline/quests/` (`quests.json`, `quests.tsv`, `chapters.json`) |
| `cgls quests events` | Expedition quest ids to story events, event map groups | `work/offline/expedition_events.tsv`, `event_map_groups.tsv` |
| **code** | | |
| `cgls code affectors` | Affector code table and parameter positions | `work/offline/affector_*.tsv` |
| `cgls code battle-ui` | Battle UI and Timeline classes | `work/offline/battle_ui_classes.tsv` |
| `cgls code strings` | Japanese string literals a player may see | `work/offline/code_japanese_strings.tsv` |
| **media** | | |
| `cgls media voice SOUND` | Voice banks to FLAC, resumable (needs vgmstream in `tools/` and ffmpeg) | `work/voice` |
| `cgls media textures OUT SPEC...` | Texture list and contact sheets per bundle group | `OUT` |
| `cgls vm scripts`, `game`, `cert`, `bepinex`, `gpu-driver` | Push files into the Hyper-V test VM with `Copy-VMFile` (VM running, Hyper-V Administrators). Guest scripts are package data in `cgls/vm/guest/`. Details: [Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md#tooling) | Guest `C:\cgls-transfer\`, `C:\Games\codegeass\`; zips in `work/vm-transfer/` |
| `cgls server training-data [--captures DIR...]` | Training rooms from split captures (only the room objects, no account data) and the card exp and growth tables from the web app's `CardUtil.js`, for our server ([Training](../../offline-server/docs/42-training.md)) | `work/offline/training.json` |
| `cgls server gacha-data [--captures DIR...]` | Gacha pools and rates from split captures of the rates popup (`gacha/probability`): per banner its pilots by rarity, its lotteries and its pick-up rate, the standard banner, and each pilot's bonus KMF (only card ids and rates are kept) ([Gacha](../../offline-server/docs/43-gacha.md)) | `work/offline/gacha.json` |
| `cgls server certs [--host NAME...]` | Local CA (made once, then reused) and a TLS certificate for our server, default name `app.lost-stories.net`. Uses the OpenSSL from Git for Windows with its own minimal config (the bundled default config has a broken `v3_ca` section). Server certificate valid 397 days (Chromium limit 398) | `work/certs/` (private): `cgls-ca.crt` (import in the VM only), `cgls-ca.key`, `server.crt`, `server.key` |

## Checked on 2026-11-13

Every command was run into a scratch folder and compared with the output of the old script, except three that write private data, need minutes of decoding or change `backup/`.

| Result | Commands |
|---|---|
| Byte-identical output | `game catalog-index`, `game textassets`, `story export`, `story fields`, `story timeline`, `story caption-match`, `quests definitions`, `quests events`, `code affectors`, `code battle-ui`, `code strings`, `web endpoints` (5 of 6 tables) |
| Differs only because the data changed | `game filelist` (the new movie of the 2026-11-12 update), `web endpoints` `web_modules.tsv` (`ArenaDeck.js` fetched after the old run) |
| Ran without error | `web files`, `web image-sheets`, `media textures`, the listing parser of `backup compare` |
| Not run, only imported | `web extract`, `media voice`, `backup supplement` |

Dropped: `catalog_resolve.py`, `read_cri_prefab.py`, `wav_check.py` (one-off checks with fixed test paths, in git history).

## Capture export (`cgls/capture/export_capture.py`)

Not a `cgls` command: a mitmproxy script for contributors, run with their own mitmproxy as `mitmdump -q -nr <file>.flows -s export_capture.py --set export_dir=<folder>`. Writes request and answer bodies of `app.lost-stories.net/api/` calls, drops all headers and the chat, money, friend, guild and system calls, and masks account ids, player name and comment. Tested 2026-11-15 on `work/captures/training1.flows`: no header token, user id, player id, name or chat room id left in the export. Guide: [Capturing game data](../introduction/60-capturing-for-contributors.md).

## Game file comparison (`cgls/contrib/collect_game_files.py`)

Not a `cgls` command: a standalone script for contributors, standard library only (Python 3.8+), run as `python collect_game_files.py <manifest> --game <install folder> [--out DIR] [--list-only] [--quick]`. Compares their three game folders with our manifest from `cgls backup manifest` and packs the files they have and we lack, or that differ, into `files.zip` with a `report.tsv` (added, changed, missing). Which files count as game content is defined once, in the script (`included()`); `cgls backup manifest` imports it, so both sides leave out the same personal data: `Vuplex.WebView`, logs, `backtrace`, `Unity` analytics, the bundle cache's `__info`. Tested 2026-11-16 on a fake game tree (added, changed, missing, personal files left out, `--quick`, refusal to write into a game folder); not yet run on the real game folders. Guide: [Sharing game files](../introduction/61-sharing-game-files.md).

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
