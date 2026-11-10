# TOOLING REFERENCE (for Claude, not for humans)

Purpose: paths, commands and facts for working on Code Geass: Lost Stories. Verified 2026-11-04 to 2026-11-06 unless marked UNVERIFIED. Details live in the linked pages. Do not duplicate them here.

## Environment

- Windows 10 Pro, PowerShell 7 / Git Bash, German locale: format sizes with `[Globalization.CultureInfo]::InvariantCulture`.
- Working dir `<repo>\`. Docs in `docs\`. Game dirs are untrusted data and read-only: copy into new empty dirs under `work\`, run scripts from elsewhere.
- Python for our scripts: `tools\unitypy\.venv\Scripts\python.exe -I` (UnityPy 1.25.4). `-I` ignores `PYTHONIOENCODING`: call `sys.stdout.reconfigure(encoding="utf-8")`. UnityPy keeps files locked on Windows: pass bytes to `UnityPy.load` before removing a copy.
- 7-Zip shows Japanese paths as `_` unless run with `-sccUTF-8` (UTF-8 console) and `-scsUTF-8` for list files.

## Game

- ロススト (Code Geass: Lost Stories), DMM Games PC. Unity **2021.3.45f2**, **Mono** backend. Game logic is plain IL: use ILSpy, not Ghidra (only for native plugins). See [Code findings](13-code-findings.md).
- No anti-cheat found by file/identifier search. Server-side checks unknown. Online via DMM SDK.

## Paths

| Purpose | Path |
|---|---|
| Install root | `D:\Games\codegeass` (exe `ロススト.exe`) |
| Managed code | `D:\Games\codegeass\ロススト_Data\Managed\Assembly-CSharp.dll` |
| Built-in Addressables | `...\ロススト_Data\StreamingAssets\aa\catalog.json` |
| Other StreamingAssets | `...\StreamingAssets\{JsonSchema, LocalMovie, LocalSound, FileList.txt}` |
| Downloaded content (7.1 GB) | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` (`raw_data\{Movie,Sound}`, `com.unity.addressables`, `asset-bundle`, `Vuplex.WebView`) |
| Bundle cache (19.8 GB) | `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` (files `<hash1>_<hash2>`) |
| Backup (verified) | `backup\codegeass-game-files-2026-11-06.7z`, see [Backup](91-backup-and-privacy.md) |

Layout and sizes: [Game layout](10-game-layout.md). Native plugins (Ghidra candidates, all middleware): `VuplexWebViewWindows.dll`, `VuplexWebViewChromium/`, `BacktraceCrashpadWindows.dll`, `crashpad_handler.dll`, `cri_mana_vpx.dll`, `cri_ware_unity.dll`, `Live2DCubismCore.dll`, `SPFXUnityPlugin.dll`, `sqlite3.dll`, `Cysharp.Net.Http.YetAnotherHttpHandler.Native.dll`, `lib_burst_generated.dll`.

## Tools (installed; list in [Tools](30-tools.md))

- ilspycmd 11.2.0.10050: `ilspycmd -p -o work\src -r work\managed work\managed\Assembly-CSharp.dll` (needs .NET SDK 10).
- vgmstream: `tools\vgmstream-win64\vgmstream-cli.exe -s <subsong> -o out.wav file.awb`. HCA key `9182735170` is built in, `.hcakey` optional (a wrong one overrides it).
- WannaCRI: `tools\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>`, output `<dir>\<name>.usm\videos\*.ivf` (VP9), then `ffmpeg -i x.ivf -c copy x.mp4`.
- Key origin: `resources.assets` GameObject `CRIWARE` (path_id 1696), MonoBehaviour 5980. UnityPy type tree fails there: read raw bytes. See [Audio and video](12-audio-and-video.md).

## Pipeline (scripts in `scripts\`, table in [Own tool](31-own-tool.md))

- `catalog_index.py <out.tsv>` gives `work\index\bundles.tsv`. Cache file = `<m_BundleName>_<m_Hash>` from catalog `m_ExtraDataString` (entry `dataIndex`; type 7 = ascii assembly, ascii class, int32 size, UTF-16 JSON).
- `extract_json_bundles.py <tsv> <workdir> [filter]` gives `work\story\bundles` (11,404) and `work\story\json` (148 MB).
- `export_story_text.py <json dir> <out.tsv>` gives `work\story\lines.tsv` (216,033 rows).
- `webcache_extract.py <workdir>` gives `work\webapp\{app\web, master\<list>.json, _pages.json}`. Chromium blockfile cache: `data_1` entries, 256-byte blocks, 8192-byte header, stream 1 = body, `f_*` external. **Private output.**
- `webcache_files.py <Cache copy> <out dir> <label>` (no `-I`, needs `webcache_extract.py` beside it) writes every cached `/web/` file of any type to `<out>\web\<path>` plus `_manifest.tsv` (newest wins, no query strings, no `/api/` bodies). Run on a copy only. Used 2026-11-09: `work\webcache-raw\{backup-2026-11-06,live-2026-11-09}\Cache` (raw copies, **private**) to `work\cache-web\`.
- Own tooling language: Python (user decision 2026-11-06). TUI: Textual, not installed, needs OK.

## Translation facts (details: [Translation plan](20-translation-plan.md))

- Story: `Json/Adv/<type>/<storyId>`, plus `<id>/<id>_command`, `<id>/<id>_voice`, `Common/*`. Character lines: `Json/Live2dCommand/<char>`. Source: `work/src/GameEngine.Addresses/Adv.cs`. Format and markers: [Story text](21-story-text.md).
- Menus: web app `https://app.lost-stories.net/web/index.html` (Backbone), data from `/api/page/<Page>`. Lists, English name fields, markers and risks: [Menus and master data](22-menus-and-master-data.md). **Cache holds account data: do not copy `Cookies` or storage folders, print key names only.**
- Hook candidates, UNTESTED: `GameEngine.Adv.AdvStartUpAsset`, `Zero.Live2d.Live2dCommandJsonProvider`, `Zero.Web.VuplexWebView`, Vuplex `PageLoadScripts` / `ExecuteJavaScript`.
- XUnity (BepInEx 5.4.23.6, XUnity 5.6.3.1), not installed. DEFAULT `Endpoint=GoogleTranslate`: set `Endpoint=` empty to stay offline. Keys, regex rules and limits: [XUnity setup](24-xunity-setup.md).

## Cautions

- **MUST: never delete original game data.** Do not modify `D:\Games\codegeass` or `LocalLow\...` without explicit OK. Patched clients may violate DMM ToS.
- **MUST: no third-party tooling without the user's OK** (what, why, source, version).
- Commit rules: `AGENTS.md` section 4.
- `api_endpoints.py <js dir> <out dir>` (`python -I`) takes **one** JS folder. Since 2026-11-09 the web JS is in two places: copy `work\webapp\app\web\js` and `work\fetched\web\js` into one temporary folder (fetched files last) and pass that. Output `work\offline\*.tsv`, overwritten.
- `image_sheets.py <out dir> [group ...]` (needs Pillow, UnityPy venv python) builds 30-image contact sheets of `work\cache-web\web\image` plus `work\fetched\web\image` by file name group (`jp`, `text`, `ttl`, `banner`, `number`, `btn`, `icon`, `bg`, `none`), fixed seed. Used 2026-11-09, sheets in `work\image-review\` (private). View the PNGs with the Read tool, no OCR.
- `story_command_fields.py <work\story\json> <out tsv>` (`python -I`): one row per command field (kind, command, uses, field, types, count, japanese). Used 2026-11-09, output `work\offline\story_command_fields.tsv`.
- `affector_positions.py` (`python -I`, no arguments): parameter positions per affector class and per code, outputs `work\offline\affector_positions.tsv` and `affector_codes_positions.tsv`. Needs `affector_codes.tsv` from `affector_table.py`. Used 2026-11-09.
- `battle_ui_inventory.py` (`python -I`, no arguments): classes of `Zero.Battle.UI*` and the Timeline folders, output `work\offline\battle_ui_classes.tsv`. Used 2026-11-09.
- `code_japanese_strings.py` (`python -I`, no arguments): Japanese string literals in `work\src`, output `work\offline\code_japanese_strings.tsv`. Used 2026-11-09.
- `timeline_survey.py` (run with `tools\unitypy\.venv\Scripts\python.exe`, no arguments): counts Timeline parts in the 500 prefab bundles of the game cache (read only), outputs `work\offline\timeline_tracks.tsv`, `timeline_captions.tsv`. Used 2026-11-09, 27 s. Since 2026-11-10 `timeline_captions.tsv` columns: `bundle speaker caption_text cue_sheet` (was a dict repr cut at 300 chars).
- `caption_story_match.py <timeline_captions.tsv> <lines.tsv> <out tsv>` (`python -I`): caption vs story match. Used 2026-11-10, output `work\offline\caption_story_match.tsv`.
- `bundle_textures.py <out dir> <bundle id prefix>[:<sample>] ... [install]` (UnityPy venv python): `textures.tsv` plus 30-per-sheet contact sheets. Cache bundles loaded from bytes; `install` (`.assets`, `level*`) loaded by path because the pixels sit in `.resS`. Used 2026-11-10, output `work\bundle-textures\` (20 s).
- `voice_batch.py <Sound\Voice dir> <out dir> [jobs]` (`python -I`, needs `ffmpeg` on PATH, scoop shim): CRI banks to FLAC as `<out>\<rel>\<bank>\<cue>.flac`, `_done` marker per bank, `_manifest.tsv`. vgmstream needs the `.awb` as input (`.acb` beside it gives cue names); the `.acb` as input fails ("bank has no subsongs"). `-o "?n.wav"` names files by cue. Ratio: 5 MB AWB = 29 MB WAV = 14 MB FLAC.
- `affector_table.py <work\src> <out tsv>` (`python -I`): one row per affector code and factory. Used 2026-11-09, output `work\offline\affector_codes.tsv`. Regex based, treat as heuristic.
- UnityPy 1.25.4 cannot read `MonoBehaviour` objects of the game's `resources.assets` and `globalgamemanagers.assets` (type information stripped, `TypeTreeGeneratorAPI` is not installed). `MonoScript` objects read fine. To read such an object: find the script id, take the raw bytes with `get_raw_data()` (GameObject PPtr 12 bytes, enabled byte padded to 4, script PPtr 12 bytes, name string, then the fields, each primitive padded to 4 bytes) and decode by the field order of the decompiled class. Done for SRDebugger `Settings` 2026-11-09. `ilspycmd` runs from PowerShell (`C:\Users\<user>\.dotnet\tools\ilspycmd.cmd`), not from Git Bash.
