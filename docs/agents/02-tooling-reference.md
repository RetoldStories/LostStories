# Tooling reference

Paths, commands and facts. Current state, workflow and pitfalls: [Agent handoff](03-agent-handoff.md). Details live in the linked pages; do not duplicate them here.

## Rules (see `CLAUDE.local.md`)

- **MUST: never delete original game data** (`D:\Games\codegeass`, `LocalLow\dmm\ロススト`, `LocalLow\Unity\dmm_ロススト`). Read-only. Copy into new empty dirs under `data\`.
- **MUST: no third-party tool install or run without the user's OK** (what, why, source, version).
- **MUST: no request to a game host and no game start without explicit OK.** Then throttle: one at a time, 2 s or more apart, stop on 429/5xx.
- Commits: cbea.ms + Conventional Commits, no attribution footer, logical batches, only when asked.
- Privacy: web cache holds account data. Never copy `Cookies` or storage folders, print key names only. `data\build\webapp\`, `data\sources\webcache\`, `data\backup\` are private.

## Environment

- Server docs (spec + prototype design, pages 30-35 and 40-45): `server/docs/`, index `README.md`, not in the mdBook. Link checks must cover both folders.
- Windows 10 Pro, PowerShell 7 and Git Bash, German locale: format sizes with `[Globalization.CultureInfo]::InvariantCulture`. Paths contain Japanese: quote them.
- Python with UnityPy: the `tools` hatch environment (`hatch run tools:python`), or the older `data\downloads\unitypy\.venv` (UnityPy 1.25.4, Pillow). `-I` ignores `PYTHONIOENCODING`: call `sys.stdout.reconfigure(encoding="utf-8")`. UnityPy locks files: pass bytes to `UnityPy.load` (except install `.assets`, whose pixels sit in `.resS`: load by path).
- 7-Zip: `-sccUTF-8 -scsUTF-8` for Japanese names.
- `ilspycmd` runs from PowerShell (`C:\Users\<user>\.dotnet\tools\ilspycmd.cmd`), not Git Bash.
- BepInEx plugins: `dotnet build plugins\<Name> -c Release` → `plugins\<Name>\bin\<Name>.dll`. csproj from the BepInEx 5 template (`BepInEx.Templates` 1.4.0 installed in the user's template cache, but `dotnet new bepinex5plugin` crashes on SDK 8 and 10: copy `plugins\CglsRedirect` instead). In the VM BepInEx needs `data\downloads\corlib-2021.3` (complete mscorlib, System.Core, System; game's are stripped), pushed by `cgls server vm bepinex`. Check members a plugin uses against `data\research\game\managed` (stripped), the build does not ([BepInEx and our plugins](../tooling/53-bepinex.md)). New NuGet packages and restores of new packages: ask first (CLAUDE.local.md section 3). Bash heredocs also mangle `\n`, `\t` in sources: same fix.

## Paths

Data outside the repo, in `../data/` (since 2026-12-13; was `local/`): [The data folder](../tooling/54-data-folder.md), old-to-new path table there; constants in `cgls/paths.py`.

| Purpose | Path |
|---|---|
| Install, exe | `D:\Games\codegeass\ロススト.exe` |
| Game code | `...\ロススト_Data\Managed\Assembly-CSharp.dll`, decompiled to `data\research\game\src` (4,038 files), others in `data\research\game\src-other` |
| Downloaded media, catalogs, web cache | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` (`raw_data`, `com.unity.addressables`, `asset-bundle`, `Vuplex.WebView`) |
| Bundle cache | `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` (`<name hash>_<content hash>`) |
| Backup | `data\backup\codegeass-complete-2026-12-06.7z.001` (7 volumes, complete, made by the contributor script, tested 2026-12-06); **the only copy**; the earlier hand-made one of 2026-12-05 was deleted from `data\backup` and from `D:\geass-backup` on 2026-12-06 (the file lists were equal but for a reordered index and `__info`); the older archives were deleted 2026-12-05 |
| Story | `data\research\game\story\json`, `data\research\game\story\lines.tsv` |
| Web app, master lists | `data\build\webapp\app\web`, `data\build\webapp\master` (private); `data\sources\fetched\web`; `data\build\web-files\web` |
| Analysis tables | `data\research\tables\*.tsv` |
| Voices (FLAC) | `data\research\game\voice\` |

## Tools

- `ilspycmd -p -o data\research\game\src -r data\research\game\managed data\research\game\managed\Assembly-CSharp.dll` (ilspycmd 11.2, .NET SDK 10).
- `data\downloads\vgmstream-win64\vgmstream-cli.exe -S 0 -o "?n.wav" <bank>.awb`. Key `9182735170` built in; a wrong `.hcakey` overrides it. Input must be the `.awb` (`.acb` beside it gives cue names); `.acb` as input fails.
- `data\downloads\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>`, output `<dir>\<name>.usm\videos\*.ivf`, then `ffmpeg -i x.ivf -c copy x.mp4`.
- UnityPy cannot read `MonoBehaviour`s of `resources.assets` and `globalgamemanagers.assets` (type trees stripped). Read `get_raw_data()`: GameObject PPtr 12 bytes, enabled byte padded to 4, script PPtr 12, name string, then fields in decompiled order, primitives padded to 4.

## CLI (`tools/`, details in [Our CLI and scripts](../tooling/51-cli.md))

- Run from `<repo>`: `hatch run tools:cgls <group> <command>`. Setup: `hatch env create tools` (downloads: ask first). Version only as `__version__` in `tools/src/cgls/__init__.py`.
- Groups (since 2026-11-17, like the book's sections): `game` (catalog-index, textassets, filelist, affectors, battle-ui, strings), `translation` (story-json, export, fields, timeline, caption-match, image-sheets, textures, voice), `server` (endpoints, events; `server vm`: scripts, game, cert, bepinex, gpu-driver), `contrib` (pack, manifest, merge: stores only), `backup` (compare, supplement). Source folders `cgls/<group>/`; contributor script `contrib/collect_game_data.py` (Python 3.12, lock file next to it; `export_capture.py` removed 2026-11-18). Game folder: `CGLS_GAME`, else the game's settings file `dmmgame.cnf`. Since 2026-11-18 (cgls-tools 0.4.0) the server's data and certificate are built by `offline-server prepare [webapp|web-files|quests|battles|training|gacha|filelist]` and `offline-server certs` (from `offline-server/`, `hatch run …`; paths from `server.toml` `[prepare]` and `[content]`; inputs only the cache copies in `data/sources/webcache/`, copy the live cache there by hand); start is `offline-server serve`.
- Defaults write to `data/...` relative to the cwd or `CGLS_ROOT`. Game paths in `cgls/paths.py`.
- Facts kept from the scripts: cache file = `<m_BundleName>_<m_Hash>` from `m_ExtraDataString`. `web endpoints` takes **one** JS folder: merge `data\build\webapp\app\web\js` and `data\sources\fetched\web\js` (fetched last). `backup compare` takes a `7z l -slt -sccUTF-8` listing; locked files show as `unreadable`. `backup supplement` refuses locked rows and existing archives. `media voice`: 5 MB AWB = 14 MB FLAC, `_done` per bank.
- New code goes into the package (`tools/src/cgls/<group>/`) with a command in `cli.py`, not into loose scripts. Throw-away checks stay in the scratchpad.

## Facts

- Unity 2021.3.45f2, Mono. Bundles built with 2019.4.31f1, not encrypted. One host `app.lost-stories.net` (API, web, `/ab/release/latest/StandaloneWindows64`).
- HCA and USM key `9182735170` (from `resources.assets` `CRIWARE` prefab, MonoBehaviour 5980).
- Story: `Json/Adv/<type>/<storyId>` plus `_command`, `_voice` files; voice lines `Json/Live2dCommand/<char>`. Hook candidates (untested): `AdvStartUpAsset`, `Live2dCommandJsonProvider`, Vuplex `PageLoadScripts` / `ExecuteJavaScript`.
- Web app: Backbone, `/api/page/<Page>?value=<models>`. Identity headers, no check server-side visible.
- Launcher args `/access_token= /viewer_id=<number> /onetime_token=`, not validated.
- XUnity default `Endpoint=GoogleTranslate`: set `Endpoint=` empty before the first start.
