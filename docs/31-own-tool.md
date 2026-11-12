# Scripts and our own tool

Updated 2026-11-10. Audience: you and Claude. Related: [Tools](30-tools.md), [Tooling reference](02-tooling-reference.md), [Our server: design](60-server-overview.md).

## Reusable scripts (`scripts/`)

Python. Run with `tools\unitypy\.venv\Scripts\python.exe -I` where UnityPy is needed, otherwise `python -I`. They only read game files and write to `work/`. Arguments and outputs per script: [Tooling reference](02-tooling-reference.md).

### Data and bundles

| Script | Purpose |
|---|---|
| `catalog_index.py` | Maps all catalog bundles to cache files |
| `compare_backup.py` | Compares the three game folders with the backup archive by size and CRC32, lists added, removed and changed files (2026-11-12) |
| `textasset_extract.py` | Writes every TextAsset of given bundles to a folder, used for the prologue battle start files (2026-11-12) |
| `quest_definitions.py` | Collects the quest objects the server embedded in cached page answers into `work/offline/quests/` (game data only, no account fields) (2026-11-12) |
| `event_tables.py` | Maps expedition quest ids to story events and lists each event's map group (2026-11-12) |
| `backup_supplement.py` | Packs the added and changed files from that list into a supplement archive that unpacks over the full backup (2026-11-12) |
| `catalog_resolve.py` | Decodes the catalog entry and bucket tables (asset to bundle dependency). Found that `Prefabs/Common/CRIWARE` has no bundle |
| `extract_json_bundles.py` | Copies JSON bundles to `work/` and extracts them. Needs UnityPy |
| `export_story_text.py` | Exports Japanese strings to a table with statistics |
| `filelist_from_info.py` | Rebuilds `filelist.json` from the local `raw_data/**/*.info` files (read-only), for the offline server boot. Output `work/offline/filelist.json` (2026-11-08) |
| `read_cri_prefab.py` | Reads the raw bytes of the `CRIWARE` prefab and prints strings (finds the HCA key). Needs UnityPy |

### Web app

| Script | Purpose |
|---|---|
| `webcache_extract.py` | Extracts the web app and game data lists from the web cache, dropping account data |
| `webcache_files.py` | Extracts every cached `/web/` file (images and all other types) from a copy of the cache into `work/cache-web/web/`, with a manifest. Never writes `/api/` bodies or query strings (2026-11-09) |
| `api_endpoints.py` | Static analysis of the minified web app: endpoint table, page model lists, web module coverage, native (Unity) commands per module. Writes `work/offline/*.tsv` (2026-11-08, re-run 2026-11-09 over all 180 modules). Takes one JS folder, so merge `work/webapp/app/web/js` and `work/fetched/web/js` into a temporary folder first |
| `image_sheets.py` | Builds labelled contact sheets of the web images, grouped by file name keywords, for counting text in images by eye (2026-11-09). No text recognition |

### Game code

| Script | Purpose |
|---|---|
| `story_command_fields.py` | Lists the JSON fields of every story command found in the extracted story JSON, with types, counts and how often a string holds Japanese. Names and counts only (2026-11-09) |
| `affector_table.py` | Builds a table of the 281 battle affector codes (factory, creator class, behaviour, named parameters) from the decompiled factories. Heuristic (2026-11-09) |
| `affector_positions.py` | Finds the parameter positions (enum order, reads, keys) of every affector class and writes a per-class and a per-code table. Static, heuristic |
| `battle_ui_inventory.py` | Lists the battle UI and Timeline classes with base class, size and Japanese literals |
| `code_japanese_strings.py` | Lists the Japanese string literals in the decompiled code, split into log messages and possibly visible ones |

### Bundles, text and media

| Script | Purpose |
|---|---|
| `timeline_survey.py` | Counts Timeline tracks and clips in the prefab bundles of the game cache and extracts the caption clip text. Since 2026-11-10 the caption table has the columns `bundle`, `speaker`, `caption_text`, `cue_sheet`. Needs UnityPy |
| `caption_story_match.py` | Checks whether the Timeline caption lines also exist in the story text (exact or substring after normalising). Output `work/offline/caption_story_match.tsv` (2026-11-10) |
| `bundle_textures.py` | Texture inventory and contact sheets for bundle groups of the game cache and for the game folder's `.assets` and `level*` files, read-only, for counting baked-in text by eye (2026-11-10). Needs UnityPy |
| `voice_batch.py` | Batch-decodes the CRI voice banks to FLAC (copies each bank to `<out>/_tmp`, decodes with vgmstream using the ACB cue names, converts to FLAC with ffmpeg, removes the copy). Resumable, writes a manifest and a speech-or-noise check (2026-11-10). Needs vgmstream and ffmpeg |
| `wav_check.py` | Speech-or-noise check for a decoded WAV (lag-1 autocorrelation). Needs `work\audio-test\{withkey,nokey}.wav` |

## Our own tool (planned, on hold)

- **Goal (your request, 2026-11-05):** one tool for the repeated tasks instead of loose scripts.
- **Python** (your decision, 2026-11-06), a CLI first and later a TUI with **Textual** (not installed, needs your OK).
- The first command was meant to be a glossary from the official English names in the master data. It is on hold with the translation.

## Our server (`offline-server/`)

A hatch and uv project with a `src` layout. Dependencies (installed with your OK): `cyclopts` 5.4.0 (command line), `loguru` 0.7.3 (logging), `pydantic` 2.14.3 (data models). Environment in `offline-server/.venv/` (ignored by git). Design, status and run command: [Our server: design](60-server-overview.md).
