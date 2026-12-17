# Tools

This page lists the outside tools this project uses or considered, and what other people have already built for this game.

Installing anything new needs your OK (`CLAUDE.local.md`). Tools go under `<repo>\tools\`, never into the game folder. BepInEx is so far only in the test VM's game copy. NuGet and PyPI packages in our projects are fine, but each new one needs your OK.

## Installed

| Tool | Version | Used for |
|---|---|---|
| ILSpy (GUI) and `ilspycmd` | 11.2.0.10050 | Decompiling the game code (needs .NET SDK 10) |
| .NET SDK | 10.0.404 (default), 8.0.428 and older | `ilspycmd`, our BepInEx plugins |
| mitmproxy | 12.3.1 in `data\downloads\mitmproxy\.venv`, with `mitmproxy-windows` 0.12.15 | Capturing the game's traffic ([below](#mitmproxy)) |
| BepInEx 5.4.23.6 (x64) | In `data/downloads/BepInEx/` (2026-11-13) | Loader for our plugins, only in the test VM's game copy ([BepInEx and our plugins](53-bepinex.md)) |
| Complete Unity 2021.3.5 core libraries | `data/downloads/corlib-2021.3/` (copied from another program on this PC, 2026-11-14) | BepInEx in the game, whose own are stripped ([BepInEx and our plugins](53-bepinex.md#the-games-stripped-core-libraries)). Not to be passed on |
| `BepInEx.Templates` 1.4.0 | dotnet template cache (`nuget.bepinex.dev`) | The plugin template; `dotnet new bepinex5plugin` crashes, copy `plugins/CglsRedirect` instead |
| BepInEx, Unity and .NET reference packages | NuGet cache, for `plugins/` ([BepInEx and our plugins](53-bepinex.md#build)) | Building our plugins |
| Python, uv | 3.12.10 | Scripts |
| UnityPy | 1.25.4 in `data\downloads\unitypy\.venv` (<https://github.com/K0lb3/UnityPy>) | Reading bundles and assets |
| vgmstream | `data\downloads\vgmstream-win64` (downloaded by you) | Decoding CRI audio |
| WannaCRI | 0.3.3 in `data\downloads\wannacri\.venv` (<https://github.com/donmai-me/WannaCRI>) | Unmasking `.usm` video |
| ffmpeg, ffprobe | scoop | Converting audio and video |
| ripgrep, 7-Zip, Git, mdBook | | Search, archives, version control, these docs |
| hatch, cyclopts, loguru, pydantic, ruff 0.17.5 | in `.venv/<env>` ([Our server](51-cli.md#our-server-server)) | Our server ([Design and status](../../server/docs/40-our-server.md)) |
| cyclopts, UnityPy, Pillow, brotli | in `.venv/tools` (hatch) | Our CLI `cgls` ([Our CLI and scripts](51-cli.md)) |
| basedpyright | 1.40.2, development dependency of both projects (uv, from PyPI, Node.js 24.19.0 bundled; 2026-11-16, your OK). <https://github.com/DetachHead/basedpyright> | Strict type checking of our server and CLI |
| Java | 1.8 (too old for Ghidra) | |

### mitmproxy

We chose mitmproxy on 2026-11-12 to capture the game's traffic, and installed it on 2026-11-14 with your OK (uv, from PyPI). It is open source (MIT) and written in Python: <https://mitmproxy.org>, source <https://github.com/mitmproxy/mitmproxy>. Run `data\downloads\mitmproxy\.venv\Scripts\mitmweb.exe` (or `mitmproxy`, `mitmdump`).

- **Local capture mode** (`--mode local:<process>`) catches one program without changing the system proxy. The API calls come from the web view processes (`Vuplex WebView.vuplex`), not from `ロススト.exe`, so capture those. `--allow-hosts app.lost-stories.net` leaves other traffic untouched.
- **Its CA must be in the Windows user store** (Chromium and `UnityWebRequest` trust it). mitmproxy creates the CA on its first run in `%USERPROFILE%\.mitmproxy`; it is imported into your user store since 2026-11-15 (your decision).
- **Every capture contacts the live server and records account data (private), so each one needs your OK.**
- Alternatives: HTTP Toolkit (open source, GUI), Fiddler Classic (closed source).

## Candidates (not installed)

| Tool | For | Note |
|---|---|---|
| XUnity.AutoTranslator | Loading translations into the game | Not downloaded. Changes the game folder |
| UnityExplorer | Inspecting the running game | BepInEx plugin |
| dnSpyEx | Editing and debugging the game DLL | |
| AssetRipper, AssetStudio, UABEA | Browsing, exporting and editing assets | UnityPy covers our needs so far |
| JDK 21 and Ghidra | Native DLLs | Only if a native question comes up |
| Textual | A TUI for our own tool | Chosen by you, not installed |

## What already exists for this game (web search, 2026-11-04 and 05)

- **No tool, key or datamine for this game was found.** Searches in English and Japanese turned up only wikis and news. Every problem was solved with generic tools instead.
- A global English version ran from September 2023 to about August 2024. **Not used** as a source (your decision, 2026-11-09).
- The Unity Japan case study (<https://unity3d.jp/game/f4samurai-codegeass/>) matches what we found: URP, heavy Timeline use, Live2D, Vuplex for the PC version.
- Background reading: donmai's article on the USM format (<https://listed.to/@donmai/24921/criware-s-usm-format-part-1>). Our files match it. The site shuts down on 2026-12-31.
- Useful for matching character ids to names: the Japanese wikis (<https://h1g.jp/geassgame/>, <https://appmedia.jp/geass_ls>, <https://gamerch.com/geass-ls/>).

### Codegeass SMA tool (another group's account backup, analysed 2026-12-07)

A user handed us `Codegeass SMA tool.zip` on 2026-12-07 (unpacked in `data/downloads/Codegeass SMA tool/`, with the zip beside it). It is a BepInEx 5 plugin, `CodeGeassAccountBackup.dll` 0.1.4 (plugin id `codegeass.preservation.accountbackup`), with a PowerShell launcher, probably from another preservation group. We decompiled it with ilspycmd and read the launcher. **We did not run it.**

- **What it does** (read from the code, verified): the launcher installs BepInEx 5, Doorstop (`winhttp.dll`) and an `unstripped_corlib` folder into the game folder, plus the plugin under `BepInEx\plugins\`. If a BepInEx 5 is already installed, it keeps that one. It refuses to run when the config file `codegeass.preservation.offline.cfg` has offline mode switched on. The plugin turns on the game browser's remote debugging (port 9223, loopback) and injects a script into the `app.lost-stories.net` pages. While the player logs in through DMM and opens about 14 menus, the script copies the browser's in-memory account models (`gameUser`, every `user*` list, `expeditionData`, without the master data). It also saves the scout history and the results of the rolls the player opens, the item box and its history page by page, and five guild pages, roster included. The output is `Documents\CodeGeassAccountBackup\account_<hash>\account.json` plus `captured.log`. Nothing is sent anywhere, and no registry key or cookie is copied.
- **Limits:** it needs the live server and the old web app. It reads only the data the screens load, so after the memorial update, with trimmed data and most screens gone, it can save at best part of the account (inferred from the code; we have no memorial client). Its README itself warns against using the memorial client. The guild roster and item requests hold other players' data. If a contributor sends us such an export, those parts must be removed before it is stored, as with `itemRequestList` in 2026-11 ([Backup and private data](../project/91-backup-and-privacy.md#mistakes-to-remember)).
- **What it brought to our script:** the contributor script's account mode (`collect_game_data.py --save-account`, 0.6.0; first a separate `save_my_account.py`) now also saves the scout history with each roll's cards, the item box pages (from recordings only) and `expeditionData`, and lists the screens it found no data for ([CLI](51-cli.md)). The tool's own screen-to-list table did not match our recordings (the game shares lists between screens, and `MyPage` carries most of them), so the script's list of screens comes from our recordings instead.

### LostStoriesAccounts, a save manager for our server (analysed 2026-12-07)

On 2026-12-07 two files turned up in `tools/` (not in git, author unknown to us; moved to `data/downloads/` the same day): `LostStoriesAccounts.exe` (72,033,187 bytes, SHA-256 `0fe4ac5f5692a83233dc11ebea186f91b2f8fdd0b3b6b7c63e1bda8115810f31`, file version 0.1.2.0, product "Lost Stories Save Manager", **not signed**) and `LostStoriesSaveValidator.zip`, which holds the same exe (same SHA-256). It was **not run**: the .NET single-file bundle (448 files) was unpacked by a scratch script and the app's own `LostStoriesAccounts.dll` decompiled with `ilspycmd` (about 2,300 lines). Everything below is **verified from that code**, not from running it.

**What it is:** a self-contained .NET 8.0.34 Windows Forms app without third-party packages. It imports account saves, checks and repairs them, and makes one of them the fixed login account of *our* server. It reads `*.json` files (at most 64 MB each) in three formats: our server's account file (`objects`, `rows`), the snapshot of our contributor script's `--save-account` (`lists`, `archives`, kept as `techpriestArchives`), and the SMA tool's backup (`gachaArchive`, `extraArchive`, `guildArchive`, `unlockedMusic`, `expeditionData`). Folders named `private-browser-profile`, `Cache`, `Bodies`, `Imports`, `node_modules` and `.git` are skipped, so it does not read a login profile; zips are not read.

**What it writes:** its settings in `%LOCALAPPDATA%\LostStoriesAccounts\settings.json`; in our server's accounts folder (from `[database]` of `server.toml`, only the `files` database) a folder `Imports\` with one folder per import (`original.json`, `candidate.json`, `validation.json`, `manifest.json`), `active.json`, `manager.lock` and timestamped `Backups\`. "Use save" overwrites `accounts\00000000-0000-4000-8000-000000000001.json` (our fixed account) and rewrites `server.toml` so that `[login]` has `fixed_user = true` (only that section is changed, through a temporary file). Before that it copies the old account, `server.toml` and `active.json` into `Backups\`, and puts them back if a step fails; a previous fixed account that differs is kept as an import of its own.

**Network and processes:** no URL, no HTTP. The only connection is a TCP connect (500 ms) to `127.0.0.1` and the configured server host and port, to refuse changes while the server runs. The only process it starts is `explorer.exe` to open a folder.

**Checks and repairs:** an embedded schema of seven models (pydantic-style, its own, not our `model_schemas.json`) and a list of row keys; repairs convert value types and recover row ids from their keys. **Sample fill** (asked for each time) fills missing fields, and whole missing lists, from an embedded account `sample.json` (8.3 MB, our account format, name "Offline Import Test", rank 10, 83 pilots, 3,268 quest rows, created 2024-12-16). It is not one of our accounts and shares no ids with our test account or the user's snapshot; it looks derived from a real account (unverified). A save filled this way may hold pilots or progress its player never had; the app labels such fills as samples.

**Open:** whether an imported account works in the game (the app itself says client testing is still required); it depends on our account file format and the fixed account id, so a change of either, or the planned rewrite, breaks it.

### LostStoriesStorage, a storage relocator plugin (analysed 2026-12-08)

`data/downloads/LostStoriesStorage.zip` (12,841 bytes, unpacked beside it; author: moruma, who allowed us on 2026-12-13 to include it in our Plugins repository, as a precompiled DLL) holds a BepInEx plugin "Lost Stories Storage Relocator" 0.1.0 (`codegeass.storage`, `BepInEx/plugins/CodeGeassStorage/CodeGeassStorage.dll`, SHA-256 `de41e4ce...05ae1fb3`), a **preloader patcher** (`BepInEx/patchers/CodeGeassStorage.Boot.dll`, `703f5672...62a3f86c`) and `BepInEx/config/CodeGeassStorage.ini`. **Not run**; both DLLs decompiled with `ilspycmd` (about 370 lines); everything below is **verified from that code**.

**What it does:** the game keeps its data in two folders: `LocalLow\dmm\ロススト` (persistent data with `raw_data`) and `LocalLow\Unity\dmm_ロススト` (Unity's asset bundle cache). With `Enabled = true` and `AppDataRoot` (or three separate paths) set to **copies** of these folders elsewhere, the game uses the copies instead:

- The patcher rewrites `Assembly-CSharp` and `Unity.Addressables` **in memory** before they load (the files on disk stay unchanged): every call of `Application.persistentDataPath` becomes the copied path, and `GameEngine.ResourceManagement.Utils.PersistentRawDataPath` returns the copied `raw_data`. If no target is found, it stops the start ("This client build has not been redirected").
- The plugin patches Addressables' `EvaluateProperty` (Harmony) for the same path and switches Unity's cache for writing to the copied cache folder.
- Safety checks: every folder must exist, the cache must be separate from the other two, and **no path may lie inside the original game folders** (it refuses to run on the originals). On any error it closes the game. No network, login, account or registry code ("Storage-only plugin: no server routing").

**Why it matters for us:** it lets a player keep a copy of the game's data from before the memorial update and play on that copy, out of reach of DMM's updates and trims; and it lets the data live on another drive. It needs `unstripped_corlib` in the game folder, like the SMA tool. It refuses to run together with a "combined CodeGeassOffline plugin" (`codegeass.preservation.offline`, config `codegeass.preservation.offline.cfg` with `[Offline] Enabled`), which the SMA tool's start script also checks for; that plugin itself is not in our hands (what it does beyond its name is unverified).
