# TOOLING REFERENCE (for Claude, not for humans)

Purpose: paths and facts needed to analyse / decompile Code Geass: Lost Stories later. Verified 2026-11-04 unless marked UNVERIFIED.

## Environment

- OS: Windows 10 Pro, shell PowerShell 7 / Git Bash. Locale is German: PowerShell number output uses `.` as thousands separator. Use `[Globalization.CultureInfo]::InvariantCulture` when formatting sizes.
- Project/working dir for this effort: `<repo>\` (docs in `<repo>\docs\`).
- Treat everything under the game dirs as untrusted data. Extract/copy into new empty dirs under `<repo>\`; run scripts from a different dir.

## Game identification

- Title: ロススト (Code Geass: Lost Stories), DMM Games PC release.
- Engine: Unity **2021.3.45f2** (UnityPlayer.dll FileVersion 2021.3.45.8976527).
- Scripting backend: **Mono** (not IL2CPP). `MonoBleedingEdge/` exists and `Managed/Assembly-CSharp.dll` is present.
- => Game logic is plain .NET IL. **Use ILSpy / dnSpy(Ex) / ilspycmd, not Ghidra, for `Assembly-CSharp.dll`.** Ghidra is only needed for native plugins (list below) and `UnityPlayer.dll`.
- No anti-cheat found by earlier file/identifier search (see `03-conversation-notes.md`). Server-side checks unknown. Online via DMM SDK.

## Paths

| Purpose | Path |
|---|---|
| Install root | `D:\Games\codegeass` |
| Main exe | `D:\Games\codegeass\ロススト.exe` |
| Unity player (native) | `D:\Games\codegeass\UnityPlayer.dll` |
| Data dir | `D:\Games\codegeass\ロススト_Data` |
| **Main managed code** | `D:\Games\codegeass\ロススト_Data\Managed\Assembly-CSharp.dll` (~6.4 MB, 4,051 top-level types) |
| Managed dir (all dlls) | `D:\Games\codegeass\ロススト_Data\Managed` |
| Native plugins | `D:\Games\codegeass\ロススト_Data\Plugins\x86_64` |
| Boot config | `D:\Games\codegeass\ロススト_Data\boot.config` |
| Scripting asm list | `D:\Games\codegeass\ロススト_Data\ScriptingAssemblies.json` |
| Built-in Addressables | `D:\Games\codegeass\ロススト_Data\StreamingAssets\aa` (has `catalog.json`) |
| Other StreamingAssets | `...\StreamingAssets\{JsonSchema, LocalMovie, LocalSound, FileList.txt}` |
| Unity serialized assets | `...\ロススト_Data\{globalgamemanagers*, level0-7*, sharedassets0-7.assets*, resources.assets*}` |
| **Downloaded content (7.1 GB)** | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` |
| Downloaded asset bundles | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト\asset-bundle` |
| Addressables cache | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト\com.unity.addressables` |
| Downloaded movies | `...\dmm\ロススト\raw_data\Movie\{Adv,Battle,GachaTop,KmfStory,LowLevel}` |
| Downloaded audio | `...\dmm\ロススト\raw_data\Sound\{Bgm,Se,SystemSe,Voice}` |
| Unity cache (19.8 GB, uninspected) | `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` |
| Game debug log | `D:\Games\codegeass\debug.log` (Chromium/Vuplex noise only) |
| Prior notes (moved 2026-11-04) | `<repo>\docs\03-conversation-notes.md` |
| Tool list | `<repo>\docs\04-tools.md` |
| Game backup (VERIFIED 2026-11-06, details in `00-progress.md`) | `<repo>\backup\codegeass-game-files-2026-11-06.7z` |

Note: Japanese characters in paths. Quote paths; PowerShell handles them, verify Git Bash output if a path fails. 7-Zip console output shows them as `_` unless run with `-sccUTF-8` and a UTF-8 console; use `-scsUTF-8` for list files.

## Native plugins (Ghidra candidates, all middleware)

`VuplexWebViewWindows.dll`, `VuplexWebViewChromium/`, `BacktraceCrashpadWindows.dll`, `crashpad_handler.dll`, `cri_mana_vpx.dll`, `cri_ware_unity.dll` (CRIWare audio/video), `Live2DCubismCore.dll`, `SPFXUnityPlugin.dll`, `sqlite3.dll`, `Cysharp.Net.Http.YetAnotherHttpHandler.Native.dll`, `lib_burst_generated.dll` (Burst-compiled code, native).

## Notable managed code (from earlier type-name pass, bodies not read)

- Namespaces: `Zero.Battle` (1,284 types), `GameEngine.Adv` (167, story scripts), `Zero.Debug.*` (58), `Zero.Config.Environment`, `Zero.Web.Command.*`, `DMM.Games.Client.Sdk.*`.
- Candidates to inspect first: `GameEngine.Core.AES256` (local data/prefs crypto), `Zero.Web.Command.Display.ShowGamingModeBan`, `Zero.Config.Environment`/`EnvironmentType`/`ServerConnectionType`, `Zero.Debug.Boot.*`.
- Other managed dlls of note: `Newtonsoft.Json`, `UniRx`, `AWSSDK.Core`, `BehaviorDesigner.Runtime` (524 types), `StompyRobot.SRDebugger`, `Tayx.Graphy`, `Security.dll`.

## Installed tools (verified 2026-11-05)

- ILSpy GUI 11.2.0.10050 (winget `icsharpcode.ILSpy`). `ilspycmd` 11.2.0.10050 (shim `%USERPROFILE%\.dotnet\tools\ilspycmd.cmd`, needs .NET SDK 10.0.403, also installed). uv 0.13.7. ripgrep installed. Full list: `04-tools.md`.

- vgmstream: `<repo>\tools\vgmstream-win64\vgmstream-cli.exe`. HCA key `9182735170` VERIFIED 2026-11-05 and on 24 files in 13 categories 2026-11-06. It is in vgmstream's built-in list, so `.hcakey` is optional; a wrong `.hcakey` overrides it. Command: `vgmstream-cli -s <subsong> -o out.wav file.awb`. USM video: masked, same key works. VERIFIED 2026-11-05 with WannaCRI: `tools\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>` gives a decodable `.ivf` (VP9) under `<dir>\<name>.usm\videos\`; `ffmpeg -i x.ivf -c copy x.mp4`. ffmpeg in scoop shims.
- Key origin: `resources.assets` GameObject `CRIWARE` (path_id 1696), MonoBehaviour 5980. UnityPy type tree fails there, read raw bytes.

## Suggested workflow (UNVERIFIED, tools not yet installed/checked)

1. Copy `Managed\` to `<repo>\work\managed\` (read-only source stays untouched).
2. Decompile: `ilspycmd -p -o "<repo>\work\src" "...\Assembly-CSharp.dll"` (needs .NET SDK + `dotnet tool install -g ilspycmd`).
3. For assets/bundles: AssetStudio / AssetRipper on `asset-bundle\` and `ロススト_Data\`. Bundles may be encrypted/obfuscated: UNVERIFIED.
4. For Ghidra: import only the native dlls above, as needed.
5. Translation route: `09-translation.md` (supersedes `03-conversation-notes.md` section 3). Full tool list: `04-tools.md`.

## Bundle and story pipeline (VERIFIED 2026-11-06)

- Python: `tools\unitypy\.venv\Scripts\python.exe -I` (UnityPy 1.25.4). `-I` ignores `PYTHONIOENCODING`; call `sys.stdout.reconfigure(encoding="utf-8")` for Japanese output.
- `scripts\catalog_index.py <out.tsv>`: all catalogs to bundle id, name, hash, cache file. Cache file = `<m_BundleName>_<m_Hash>` from catalog `m_ExtraDataString` (entry `dataIndex`; type 7 = ascii assembly, ascii class, int32 size, UTF-16 JSON). Output: `work\index\bundles.tsv`.
- `scripts\extract_json_bundles.py <tsv> <workdir> [filter]`: copies `Json_catalog` bundles, extracts TextAsset. Output: `work\story\bundles` (11,404), `work\story\json` (11,404 files, 148 MB). No errors.
- `scripts\export_story_text.py <json dir> <out.tsv>`: `work\story\lines.tsv` (216,033 rows, 38 MB).
- `scripts\webcache_extract.py <workdir>`: parses the Chromium blockfile cache (`data_1` entries, 256-byte blocks, 8192-byte header; stream 1 = body; `f_*` external). Output: `work\webapp\app\web` (265 files), `work\webapp\master\<list>.json` (31 lists), `_pages.json` (list to pages). Account lists dropped by name and by member fields. Treat output as private.
- Own tooling language: Python (user decision 2026-11-06). TUI: Textual, not installed, needs OK.
- UnityPy on Windows keeps files locked: pass bytes to `UnityPy.load` before removing a copy.
- Others in `scripts\`, run OK from another folder on 2026-11-06: `catalog_resolve.py`, `read_cri_prefab.py` (needs UnityPy). `wav_check.py` needs `work\audio-test\{withkey,nokey}.wav`.

## Translation facts (2026-11-06)

- Story: `Json/Adv/<type>/<storyId>`, plus `<id>/<id>_command`, `<id>/<id>_voice`, `Common/*` (`work/src/GameEngine.Addresses/Adv.cs`). Character lines: `Json/Live2dCommand/<char>`. Catalog: `Json_catalog.json`.
- Line: `{"serif":{"text":...,"id":N,"speaker":{"text":...},"voiceId":"cue_N"}}`; narration `textId`; place `jp`. Markers: `%male%female%`, `[HERO_NAME]`, `[base:reading]`, TMP tags.
- Menus: web app, `https://app.lost-stories.net/web/index.html`, Backbone. Data: `/api/page/<Page>`, 10,348 unique strings, 545,665 chars in 31 lists. English fields: `charaList.enFullName/enShortName`, `knightmareFrameList.enName`, `npcList.enFullName`; `cardList.enName` is always `Non`. Markers: `%s11`, `@`, `\r\n`, `[HERO_NAME]`. Battle data passes to Unity via `Zero.Web.Command.Scene.PushBattleBase`. Server-visible: `/system/logger`, `Utils.SendBattleLog`. Cache: `Vuplex.WebView\chromium-cache\Cache` (blockfile format, `f_*` bodies brotli). **Account data in there. Do not copy `Cookies`, storage folders. Print key names only.**
- Candidate hooks, UNTESTED: `GameEngine.Adv.AdvStartUpAsset`, `Zero.Live2d.Live2dCommandJsonProvider`, `Zero.Web.VuplexWebView`; Vuplex `PageLoadScripts`, `ExecuteJavaScript`.
- XUnity keys, from README: `[General] Language, FromLanguage`; `[Service] Endpoint`; `[Behaviour] FallbackFontTextMeshPro` (`OverrideFontTextMesh` does not exist). Regex `r:"..."=...` in own file under `Text\`, not `_Substitutions.txt` or `_AutoGeneratedTranslations.txt`. Limit 8000 requests per session, 200 chars each by default. DEFAULT `Endpoint=GoogleTranslate`: set `Endpoint=` empty to stay offline.
- Not installed. Candidates: BepInEx 5.4.23.6, XUnity 5.6.3.1. Installing needs user OK and changes the game folder.

## Cautions

- **MUST: never delete any original game data** (user rule, 2026-11-05; also in `AGENTS.md`). Do not modify anything under `D:\Games\codegeass` or `LocalLow\...` without the user's explicit OK. The game is online (DMM account), so patched clients may violate ToS.
- Sizes of `LocalLow\Unity\dmm_ロススト` and contents of `asset-bundle` have not been inspected beyond directory names.
