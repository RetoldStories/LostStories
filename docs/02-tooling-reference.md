# TOOLING REFERENCE (for Claude, not for humans)

Paths, commands and facts. Updated 2026-11-12. Details live in the linked pages; do not duplicate them here.

## Rules (see `AGENTS.md`)

- **MUST: never delete original game data** (`D:\Games\codegeass`, `LocalLow\dmm\ロススト`, `LocalLow\Unity\dmm_ロススト`). Read-only. Copy into new empty dirs under `work\`.
- **MUST: no third-party tool install or run without the user's OK** (what, why, source, version).
- **MUST: no request to a game host and no game start without explicit OK.** Then throttle: one at a time, 2 s or more apart, stop on 429/5xx.
- Commits: cbea.ms + Conventional Commits, no attribution footer, logical batches, only when asked.
- Privacy: web cache holds account data. Never copy `Cookies` or storage folders, print key names only. `work\webapp\`, `work\webcache-raw\`, `backup\` are private.

## Environment

- Windows 10 Pro, PowerShell 7 and Git Bash, German locale: format sizes with `[Globalization.CultureInfo]::InvariantCulture`. Paths contain Japanese: quote them.
- Python with UnityPy: `tools\unitypy\.venv\Scripts\python.exe -I` (UnityPy 1.25.4, Pillow). `-I` ignores `PYTHONIOENCODING`: call `sys.stdout.reconfigure(encoding="utf-8")`. UnityPy locks files: pass bytes to `UnityPy.load` (except install `.assets`, whose pixels sit in `.resS`: load by path).
- Bash heredocs mangle `\\u` in Python sources: write a script file instead.
- 7-Zip: `-sccUTF-8 -scsUTF-8` for Japanese names.
- `ilspycmd` runs from PowerShell (`C:\Users\<user>\.dotnet\tools\ilspycmd.cmd`), not Git Bash.

## Paths

| Purpose | Path |
|---|---|
| Install, exe | `D:\Games\codegeass\ロススト.exe` |
| Game code | `...\ロススト_Data\Managed\Assembly-CSharp.dll`, decompiled to `work\src` (4,038 files), others in `work\src-other` |
| Downloaded media, catalogs, web cache | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` (`raw_data`, `com.unity.addressables`, `asset-bundle`, `Vuplex.WebView`) |
| Bundle cache | `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` (`<name hash>_<content hash>`) |
| Backup | `backup\codegeass-game-files-2026-11-06.7z` |
| Story | `work\story\json`, `work\story\lines.tsv` |
| Web app, master lists | `work\webapp\app\web`, `work\webapp\master` (private); `work\fetched\web`; `work\cache-web\web` |
| Analysis tables | `work\offline\*.tsv` |
| Voices (FLAC) | `work\voice\` |

## Tools

- `ilspycmd -p -o work\src -r work\managed work\managed\Assembly-CSharp.dll` (ilspycmd 11.2, .NET SDK 10).
- `tools\vgmstream-win64\vgmstream-cli.exe -S 0 -o "?n.wav" <bank>.awb`. Key `9182735170` built in; a wrong `.hcakey` overrides it. Input must be the `.awb` (`.acb` beside it gives cue names); `.acb` as input fails.
- `tools\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>`, output `<dir>\<name>.usm\videos\*.ivf`, then `ffmpeg -i x.ivf -c copy x.mp4`.
- UnityPy cannot read `MonoBehaviour`s of `resources.assets` and `globalgamemanagers.assets` (type trees stripped). Read `get_raw_data()`: GameObject PPtr 12 bytes, enabled byte padded to 4, script PPtr 12, name string, then fields in decompiled order, primitives padded to 4.

## Scripts (`scripts\`, overview in [Our CLI and scripts](51-cli.md))

| Script | Usage | Output |
|---|---|---|
| `catalog_index.py <out.tsv>` | UnityPy venv | `work\index\bundles.tsv`. Cache file = `<m_BundleName>_<m_Hash>` from `m_ExtraDataString` |
| `compare_backup.py <7z -slt listing> <out.tsv>` | system Python `-I -X utf8`, about 5 min | `work\update-2026-11-12\diff-vs-backup.tsv`. Locked files show as `unreadable` |
| `textasset_extract.py <out> <bundle> [...]` | UnityPy venv `-I` | `work\battlestart\prologue_0{1,2}.json` |
| `quest_definitions.py <out dir> <Cache copy> [...]` | UnityPy venv, no `-I` (needs `webcache_extract.py` beside it) | `work\offline\quests\{quests.json, quests.tsv}`, 4,902 quests. Keeps only objects with `questId` and `questType` |
| `event_tables.py <quests.json> <master dir> <bundles.tsv> <out>` | `-I` | `work\offline\{expedition_events, event_map_groups}.tsv`. Rule: expedition `eventId` = story id + 1 |
| `backup_supplement.py <diff.tsv> <out.7z>` | system Python `-I -X utf8`, 7z on PATH, game closed | Supplement archive in `backup\`, tested. Refuses locked rows and existing archives |
| `extract_json_bundles.py <tsv> <workdir> [filter]` | UnityPy venv | `work\story\bundles`, `work\story\json` |
| `export_story_text.py <json dir> <out.tsv>` | `-I` | `work\story\lines.tsv` (216,033 rows) |
| `filelist_from_info.py <raw_data> <out>` | `-I` | `work\offline\filelist.json` |
| `webcache_extract.py <workdir>` | `-I` | `work\webapp\{app\web, master, _pages.json}`. **Private** |
| `webcache_files.py <Cache copy> <out> <label>` | no `-I`, needs `webcache_extract.py` beside it | `<out>\web\<path>`, `_manifest.tsv`. Copies only |
| `api_endpoints.py <js dir> <out dir>` | `-I`. Takes **one** JS folder: merge `work\webapp\app\web\js` and `work\fetched\web\js` (fetched last) into a temp folder | `work\offline\{endpoints,pages,models,web_modules,commands,page_commands}.tsv` |
| `image_sheets.py <out> [group ...]` | UnityPy venv | Web image sheets, `work\image-review\` (private) |
| `story_command_fields.py <json dir> <out>` | `-I` | `work\offline\story_command_fields.tsv` |
| `affector_table.py <work\src> <out>` | `-I`, heuristic | `work\offline\affector_codes.tsv` |
| `affector_positions.py` | `-I`, needs `affector_codes.tsv` | `work\offline\affector_positions.tsv`, `affector_codes_positions.tsv` |
| `battle_ui_inventory.py` | `-I` | `work\offline\battle_ui_classes.tsv` |
| `code_japanese_strings.py` | `-I` | `work\offline\code_japanese_strings.tsv` |
| `timeline_survey.py` | UnityPy venv, 27 s | `work\offline\timeline_tracks.tsv`, `timeline_captions.tsv` (`bundle speaker caption_text cue_sheet`) |
| `caption_story_match.py <captions> <lines.tsv> <out>` | `-I` | `work\offline\caption_story_match.tsv` |
| `bundle_textures.py <out> <prefix>[:<n>] ... [install]` | UnityPy venv, 20 s | `work\bundle-textures\{textures.tsv, sheets\}` |
| `voice_batch.py <Sound\Voice> <out> [jobs]` | `-I`, ffmpeg on PATH, resumable (`_done` per bank) | `work\voice\`, `_manifest.tsv`. 5 MB AWB = 14 MB FLAC |
| `read_cri_prefab.py`, `catalog_resolve.py`, `wav_check.py` | one-off checks | |

## Facts

- Unity 2021.3.45f2, Mono. Bundles built with 2019.4.31f1, not encrypted. One host `app.lost-stories.net` (API, web, `/ab/release/latest/StandaloneWindows64`).
- HCA and USM key `9182735170` (from `resources.assets` `CRIWARE` prefab, MonoBehaviour 5980).
- Story: `Json/Adv/<type>/<storyId>` plus `_command`, `_voice` files; voice lines `Json/Live2dCommand/<char>`. Hook candidates (untested): `AdvStartUpAsset`, `Live2dCommandJsonProvider`, Vuplex `PageLoadScripts` / `ExecuteJavaScript`.
- Web app: Backbone, `/api/page/<Page>?value=<models>`. Identity headers, no DMM check server-side visible.
- Launcher args `/access_token= /viewer_id=<number> /onetime_token=`, not validated.
- XUnity default `Endpoint=GoogleTranslate`: set `Endpoint=` empty before the first start.
