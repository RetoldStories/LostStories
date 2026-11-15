# TOOLING REFERENCE (for Claude, not for humans)

Paths, commands and facts. Updated 2026-11-13. Details live in the linked pages; do not duplicate them here.

## Rules (see `AGENTS.md`)

- **MUST: never delete original game data** (`D:\Games\codegeass`, `LocalLow\dmm\ロススト`, `LocalLow\Unity\dmm_ロススト`). Read-only. Copy into new empty dirs under `work\`.
- **MUST: no third-party tool install or run without the user's OK** (what, why, source, version).
- **MUST: no request to a game host and no game start without explicit OK.** Then throttle: one at a time, 2 s or more apart, stop on 429/5xx.
- Commits: cbea.ms + Conventional Commits, no attribution footer, logical batches, only when asked.
- Privacy: web cache holds account data. Never copy `Cookies` or storage folders, print key names only. `work\webapp\`, `work\webcache-raw\`, `backup\` are private.

## Environment

- Server docs (spec + prototype design, pages 30-33, 35, 40, 41): `offline-server/docs/`, index `README.md`, not in the mdBook. Link checks must cover both folders.

- Windows 10 Pro, PowerShell 7 and Git Bash, German locale: format sizes with `[Globalization.CultureInfo]::InvariantCulture`. Paths contain Japanese: quote them.
- Python with UnityPy: the `cgls-tools` venv (`cgls-tools\.venv\Scripts\python.exe`), or the older `tools\unitypy\.venv` (UnityPy 1.25.4, Pillow). `-I` ignores `PYTHONIOENCODING`: call `sys.stdout.reconfigure(encoding="utf-8")`. UnityPy locks files: pass bytes to `UnityPy.load` (except install `.assets`, whose pixels sit in `.resS`: load by path).
- mitmproxy CA **stays installed** in the user Root store since 2026-11-15 (user's decision): skip import and removal steps for captures. Captures still need the user's OK each time.
- offline-server: a module imported only to register actions (`@action`) must be imported in `server.py` with `# noqa: F401`, or `hatch fmt` (ruff F401 fix) deletes the import and the action silently stays unhandled (happened 2026-11-15 with `money`). Tests must check registration through the server, not import the module themselves. After `hatch fmt`, read what "N fixed" changed.
- **Never run `hatch check`** (hatch 1.18) in our projects: it does not use `hatch-static-analysis` but creates its own `hatch-check-code`/`hatch-check-fmt` envs with hatch's default ruff (0.13.2) and rules, i.e. installs packages without asking and ignores `ruff.toml`. Happened once, 2026-11-15 (envs deleted, one wrong import fix undone). Keep `hatch fmt` until it is removed (your decision, 2026-11-15); switching needs those envs defined in `hatch.toml` first, with your OK.
- Bash heredocs mangle `\\u` in Python sources: write a script file instead.
- 7-Zip: `-sccUTF-8 -scsUTF-8` for Japanese names.
- `ilspycmd` runs from PowerShell (`C:\Users\<user>\.dotnet\tools\ilspycmd.cmd`), not Git Bash.
- BepInEx plugins: `dotnet build plugins\<Name> -c Release` → `plugins\<Name>\bin\<Name>.dll`. csproj from the BepInEx 5 template (`BepInEx.Templates` 1.4.0 installed in the user's template cache, but `dotnet new bepinex5plugin` crashes on SDK 8 and 10: copy `plugins\CglsRedirect` instead). In the VM BepInEx needs `tools\corlib-2021.3` (complete mscorlib, System.Core, System; game's are stripped), pushed by `cgls vm bepinex`. Check members a plugin uses against `work\managed` (stripped), the build does not ([53](53-our-bepinex-plugin.md)). New NuGet packages and restores of new packages: ask first (AGENTS.md section 3). Bash heredocs also mangle `\n`, `\t` in sources: same fix.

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

## CLI (`cgls-tools/`, details in [Our CLI and scripts](51-cli.md))

- Run from `<repo>`: `cgls-tools\.venv\Scripts\cgls.exe <group> <command>` (or `uv run --project cgls-tools cgls ...`). Setup: `uv sync` in `cgls-tools`. Version only in `cgls-tools/pyproject.toml`.
- Groups: `game` (catalog-index, extract-json, textassets, filelist), `backup` (compare, supplement), `story` (export, fields, timeline, caption-match), `web` (extract, files, endpoints, image-sheets), `quests` (definitions, events), `code` (affectors, battle-ui, strings), `media` (voice, textures).
- Defaults write to `work/...` relative to the cwd or `CGLS_ROOT`. Game paths in `cgls/paths.py`.
- Facts kept from the scripts: cache file = `<m_BundleName>_<m_Hash>` from `m_ExtraDataString`. `web endpoints` takes **one** JS folder: merge `work\webapppp\web\js` and `worketched\web\js` (fetched last). `backup compare` takes a `7z l -slt -sccUTF-8` listing; locked files show as `unreadable`. `backup supplement` refuses locked rows and existing archives. `media voice`: 5 MB AWB = 14 MB FLAC, `_done` per bank.
- New code goes into the package (`cgls-tools/src/cgls/<group>/`) with a command in `cli.py`, not into loose scripts. Throw-away checks stay in the scratchpad.

## Facts

- Unity 2021.3.45f2, Mono. Bundles built with 2019.4.31f1, not encrypted. One host `app.lost-stories.net` (API, web, `/ab/release/latest/StandaloneWindows64`).
- HCA and USM key `9182735170` (from `resources.assets` `CRIWARE` prefab, MonoBehaviour 5980).
- Story: `Json/Adv/<type>/<storyId>` plus `_command`, `_voice` files; voice lines `Json/Live2dCommand/<char>`. Hook candidates (untested): `AdvStartUpAsset`, `Live2dCommandJsonProvider`, Vuplex `PageLoadScripts` / `ExecuteJavaScript`.
- Web app: Backbone, `/api/page/<Page>?value=<models>`. Identity headers, no DMM check server-side visible.
- Launcher args `/access_token= /viewer_id=<number> /onetime_token=`, not validated.
- XUnity default `Endpoint=GoogleTranslate`: set `Endpoint=` empty before the first start.
