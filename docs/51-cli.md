# Our CLI and scripts

Updated 2026-11-13. Audience: you and Claude. Related: [Tools](50-tools.md), [Tooling reference](02-tooling-reference.md), [Our server](40-our-server.md).

## In short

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

Dependencies: `cyclopts` 5.4, `UnityPy` 1.25.4, `Pillow` 13, `brotli` 1.2 (the versions already in use before, nothing new).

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
| `cgls quests definitions` | Quest objects from cached server answers, no account fields | `work/offline/quests/` |
| `cgls quests events` | Expedition quest ids to story events, event map groups | `work/offline/expedition_events.tsv`, `event_map_groups.tsv` |
| **code** | | |
| `cgls code affectors` | Affector code table and parameter positions | `work/offline/affector_*.tsv` |
| `cgls code battle-ui` | Battle UI and Timeline classes | `work/offline/battle_ui_classes.tsv` |
| `cgls code strings` | Japanese string literals a player may see | `work/offline/code_japanese_strings.tsv` |
| **media** | | |
| `cgls media voice SOUND` | Voice banks to FLAC, resumable (needs vgmstream in `tools/` and ffmpeg) | `work/voice` |
| `cgls media textures OUT SPEC...` | Texture list and contact sheets per bundle group | `OUT` |
| `cgls vm scripts`, `game`, `cert`, `bepinex`, `gpu-driver` | Push files into the Hyper-V test VM with `Copy-VMFile` (VM running, Hyper-V Administrators). Guest scripts are package data in `cgls/vm/guest/`. Details: [Testing in a Hyper-V VM](42-testing-in-a-vm.md#tooling) | Guest `C:\cgls-transfer\`, `C:\Games\codegeass\`; zips in `work/vm-transfer/` |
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

## Later

- **Textual TUI** on top of the CLI (your decision 2026-11-06, not installed, needs your OK).
- **Translation commands** (export for the translator, import, glossary from the master data) belong here when translation work starts.

## Our server (`offline-server/`)

A separate hatch and uv project with a `src` layout. Dependencies (installed with your OK): `cyclopts` 5.4.0, `loguru` 0.7.3, `pydantic` 2.14.3. `uv.lock` records the resolved versions.

| File | Holds |
|---|---|
| `pyproject.toml` | Project metadata and dependencies only |
| `hatch.toml` | Build target and environments. Hatch installs with uv |
| `ruff.toml` | Code style: ruff defaults, except line length 80 and two-space indents (your choice, 2026-11-13) |

Every hatch environment has its own folder under `offline-server/.venv/` (your choice, 2026-11-13):

| Environment | Folder | Used by |
|---|---|---|
| `default` | `.venv/default` | `hatch run ...`, the server |
| `hatch-static-analysis` | `.venv/hatch-static-analysis` | `hatch fmt`, with `ruff` 0.17.5 pinned in `hatch.toml` |
| `hatch-test` | `.venv/hatch-test` | `hatch test` (not used: it would download pytest first, which needs your OK; the tests run with `unittest` in `default`) |

Run from `offline-server/`:

| Command | What it does |
|---|---|
| `hatch fmt` | Lint with fixes, then format |
| `hatch fmt --check` | Lint and format check, changes nothing |
| `hatch fmt --linter` / `--formatter` | Only one of the two |
| `hatch run python -m unittest discover tests` | The tests (standard library `unittest`, no extra package) |
| `uv lock` | Update `uv.lock` after a dependency change |

Use hatch, not `uv sync` or `uv run`: uv would expect a single environment at `.venv/` itself.

Server settings live in `offline-server/server.toml` (2026-11-13), see [Our server: design](40-our-server.md). With `cert` and `key` the server speaks HTTPS (TLS 1.2+, ALPN `http/1.1` only, handshake in the request thread). Certificates: `cgls server certs`. Design, status and run command: [Design and status](40-our-server.md).
