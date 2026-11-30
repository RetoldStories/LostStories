# Tools

This page lists the outside tools this project uses or considered, and what other people have already built for this game.

Installing anything new needs your OK (`CLAUDE.local.md`). Tools go under `<repo>\tools\`, never into the game folder. BepInEx is so far only in the test VM's game copy. NuGet and PyPI packages in our projects are fine, but each new one needs your OK.

## Installed

| Tool | Version | Used for |
|---|---|---|
| ILSpy (GUI) and `ilspycmd` | 11.2.0.10050 | Decompiling the game code (needs .NET SDK 10) |
| .NET SDK | 10.0.404 (default), 8.0.428 and older | `ilspycmd`, our BepInEx plugins |
| mitmproxy | 12.3.1 in `local\downloads\mitmproxy\.venv`, with `mitmproxy-windows` 0.12.15 | Capturing the game's traffic ([below](#mitmproxy)) |
| BepInEx 5.4.23.6 (x64) | In `local/downloads/BepInEx/` (2026-11-13) | Loader for our plugins, only in the test VM's game copy ([BepInEx and our plugins](53-bepinex.md)) |
| Complete Unity 2021.3.5 core libraries | `local/downloads/corlib-2021.3/` (copied from another program on this PC, 2026-11-14) | BepInEx in the game, whose own are stripped ([BepInEx and our plugins](53-bepinex.md#the-games-stripped-core-libraries)). Not to be passed on |
| `BepInEx.Templates` 1.4.0 | dotnet template cache (`nuget.bepinex.dev`) | The plugin template; `dotnet new bepinex5plugin` crashes, copy `plugins/CglsRedirect` instead |
| BepInEx, Unity and .NET reference packages | NuGet cache, for `plugins/` ([BepInEx and our plugins](53-bepinex.md#build)) | Building our plugins |
| Python, uv | 3.12.10 | Scripts |
| UnityPy | 1.25.4 in `local\downloads\unitypy\.venv` (<https://github.com/K0lb3/UnityPy>) | Reading bundles and assets |
| vgmstream | `local\downloads\vgmstream-win64` (downloaded by you) | Decoding CRI audio |
| WannaCRI | 0.3.3 in `local\downloads\wannacri\.venv` (<https://github.com/donmai-me/WannaCRI>) | Unmasking `.usm` video |
| ffmpeg, ffprobe | scoop | Converting audio and video |
| ripgrep, 7-Zip, Git, mdBook | | Search, archives, version control, these docs |
| hatch, cyclopts, loguru, pydantic, ruff 0.17.5 | in `.venv/<env>` ([Our server](51-cli.md#our-server-server)) | Our server ([Design and status](../../server/docs/40-our-server.md)) |
| cyclopts, UnityPy, Pillow, brotli | in `.venv/tools` (hatch) | Our CLI `cgls` ([Our CLI and scripts](51-cli.md)) |
| basedpyright | 1.40.2, development dependency of both projects (uv, from PyPI, Node.js 24.19.0 bundled; 2026-11-16, your OK). <https://github.com/DetachHead/basedpyright> | Strict type checking of our server and CLI |
| Java | 1.8 (too old for Ghidra) | |

### mitmproxy

We chose mitmproxy on 2026-11-12 to capture the game's traffic, and installed it on 2026-11-14 with your OK (uv, from PyPI). It is open source (MIT) and written in Python: <https://mitmproxy.org>, source <https://github.com/mitmproxy/mitmproxy>. Run `local\downloads\mitmproxy\.venv\Scripts\mitmweb.exe` (or `mitmproxy`, `mitmdump`).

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
