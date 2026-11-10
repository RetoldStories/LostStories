# Wishlist: own tooling

Date: 2026-11-05. Audience: you and Claude. Related: [Progress](00-progress.md), [Audio and video](12-audio-and-video.md).

**Goal (your request, 2026-11-05):** write our own Python or Rust script, ideally with a TUI, for the repeated tasks instead of one-off commands. Not started.

Candidate tasks for the tool:

| Task | Status of the know-how |
|---|---|
| Decode voices (`.awb`/`.acb` to WAV or FLAC) with key `9182735170` | Works with vgmstream, see [Audio and video](12-audio-and-video.md). Batch run deferred by you |
| Decode `.usm` videos (remove the video mask, remux to MP4) | Works for one clip with WannaCRI, see Code findings. Our script could wrap it or reimplement it |
| Map catalog entries to cache files (`<hash1>_<hash2>`) and extract assets | **Works**: `scripts/catalog_index.py` (2026-11-06). Extraction exists for JSON only |
| Compare the cache with the catalogs (report only, never delete) | Done once in a throwaway script, results in [Game layout](10-game-layout.md) |
| Browse and search story text and data | Data is ready in `work/story/lines.tsv`. A good first use for a TUI |
| Export story text to a translation table | **Works**: `scripts/export_story_text.py` (2026-11-06) |
| Extract the web app and game data lists from the cache | **Works**: `scripts/webcache_extract.py` (2026-11-06) |
| Build a glossary from official English names | Not started. Data in `work/webapp/master/` |

**Language: Python (your decision, 2026-11-06).** The hardest step, reading Unity bundles, already works with UnityPy, and WannaCRI and the existing `scripts/` are Python too. Any in-game plugin will be C# regardless.

**Shape (recommendation, not yet decided):** CLI first, adding a TUI once the commands are stable.

**TUI framework (your decision, 2026-11-06):** use [Textual](https://textual.textualize.io/). It is not installed yet, and installing it still needs your OK. Your earlier note named `ratatui` for a Rust TUI, which no longer applies unless a part moves to Rust.


## Existing scripts (`scripts/`)

Hard-coded paths, all tested 2026-11-06 unless noted. Run with `tools\unitypy\.venv\Scripts\python.exe -I` where UnityPy is needed.

| Script | Purpose |
|---|---|
| `catalog_index.py` | Maps all catalog bundles to cache files |
| `catalog_resolve.py` | Decodes the catalog entry and bucket tables (asset to bundle dependency). Found that `Prefabs/Common/CRIWARE` has no bundle |
| `extract_json_bundles.py` | Copies JSON bundles to `work/` and extracts them. Needs UnityPy |
| `export_story_text.py` | Exports Japanese strings to a table with statistics |
| `webcache_extract.py` | Extracts the web app and game data lists from the web cache, dropping account data |
| `webcache_files.py` | Extracts every cached `/web/` file (images and all other types) from a copy of the cache into `work/cache-web/web/`, with a manifest. Never writes `/api/` bodies or query strings (2026-11-09) |
| `image_sheets.py` | Builds labelled contact sheets of the web images, grouped by file name keywords, for counting text in images by eye (2026-11-09). No text recognition |
| `story_command_fields.py` | Lists the JSON fields of every story command found in the extracted story JSON, with types, counts and how often a string holds Japanese. Names and counts only (2026-11-09) |
| `affector_table.py` | Builds a table of the 281 battle affector codes (factory, creator class, behaviour, named parameters) from the decompiled factories. Heuristic (2026-11-09) |
| `affector_positions.py` | Finds the parameter positions (enum order, reads, keys) of every affector class and writes a per-class and a per-code table. Static, heuristic |
| `battle_ui_inventory.py` | Lists the battle UI and Timeline classes with base class, size and Japanese literals |
| `code_japanese_strings.py` | Lists the Japanese string literals in the decompiled code, split into log messages and possibly visible ones |
| `timeline_survey.py` | Counts Timeline tracks and clips in the prefab bundles of the game cache and extracts the caption clip text. Since 2026-11-10 the caption table has the columns `bundle`, `speaker`, `caption_text`, `cue_sheet`. Needs UnityPy |
| `caption_story_match.py` | Checks whether the Timeline caption lines also exist in the story text (exact or substring after normalising). Output `work/offline/caption_story_match.tsv` (2026-11-10) |
| `bundle_textures.py` | Texture inventory and contact sheets for bundle groups of the game cache and for the game folder's `.assets` and `level*` files, read-only, for counting baked-in text by eye (2026-11-10). Needs UnityPy |
| `voice_batch.py` | Batch-decodes the CRI voice banks to FLAC (copies each bank to `<out>/_tmp`, decodes with vgmstream using the ACB cue names, converts to FLAC with ffmpeg, removes the copy). Resumable, writes a manifest and a speech-or-noise check (2026-11-10). Needs vgmstream and ffmpeg |
| `filelist_from_info.py` | Rebuilds `filelist.json` from the local `raw_data/**/*.info` files (read-only), for the offline server boot. Output `work/offline/filelist.json` (2026-11-08) |
| `api_endpoints.py` | Static analysis of the minified web app: endpoint table, page model lists, web module coverage, native (Unity) commands per module. Writes `work/offline/*.tsv` (2026-11-08, re-run 2026-11-09 over all 180 modules). Takes one JS folder, so merge `work/webapp/app/web/js` and `work/fetched/web/js` into a temporary folder first |
| `read_cri_prefab.py` | Reads the raw bytes of the `CRIWARE` prefab and prints strings (finds the HCA key). Needs UnityPy |
| `wav_check.py` | Speech-or-noise check for a decoded WAV (lag-1 autocorrelation). Needs `work\audio-test\{withkey,nokey}.wav` |

## Offline server project (`offline-server/`)

Python project with a `src` layout, built with hatchling and managed with uv (moved here from `scripts/offline_server.py` on 2026-11-08, no code changes). Three dependencies, all your request: `loguru` (logging), `cyclopts` (command line arguments) and `pydantic` (data models). Everything else is the standard library. Hatch environment (created with your OK on 2026-11-08, moved into the project the same day): `offline-server/.venv/`, set by `path = ".venv"` in `[tool.hatch.envs.default]` and ignored by git. The old copy under `%LOCALAPPDATA%` was removed with `hatch env remove`. Installed: cyclopts 5.4.0, loguru 0.7.3, pydantic 2.14.3 (pydantic-core 2.50.4). Hatch does not expand `{env_name}` in `path`, and extra envs inherit the default path, so each extra env must set its own. Entry point `offline-server`, module `offline_server.server`. What it does: [API analysis](41-api-analysis.md). Run it with `hatch run offline-server ...` from `offline-server/`. Boot routes under `/ab/release/latest/StandaloneWindows64/` added 2026-11-08 (hash files and catalogs from `--addressables`, `filelist.json` from `--filelist`, other files from `--raw-data`; GET and HEAD), **tested 2026-11-08 with curl on 127.0.0.1**, first with stand-in modules, then again in the hatch environment with the real loguru and cyclopts (cyclopts parsed all options, loguru wrote screen and JSON-lines log). The route logic works (hash files, `filelist.json`, both catalogs on GET and HEAD, a raw file, 404s, path escapes refused, `catalog.json` byte-identical over 72 MB, the earlier `/web` and `/api/page` routes). `--help` shows the module docstring as plain text with the angle-bracket placeholders dropped (cosmetic, not changed). Run command, from `offline-server/`: `hatch run offline-server --web ../work/webapp/app/web --extra ../work/fetched/web --extra ../work/cache-web/web --master ../work/webapp/master --models ../work/offline/models.tsv --addressables "C:/Users/<user>/AppData/LocalLow/dmm/ロススト/com.unity.addressables" --filelist ../work/offline/filelist.json --raw-data "C:/Users/<user>/AppData/LocalLow/dmm/ロススト/raw_data" --port 18080`. Test with the installed `curl` against `127.0.0.1` only.
