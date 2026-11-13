# Project log

Audience: you and Claude. Newest entries last. Related: [Progress](00-progress.md), [Backup and private data](91-backup-and-privacy.md).

| Date | What happened | Details |
|---|---|---|
| 2026-10-12 | Translation chat writeup saved on the desktop | [Translation plan](20-translation-plan.md) |
| 2026-10-18 | Anti-cheat check by file and identifier search: nothing found | [Code findings](12-game-code.md) |
| 2026-11-04 | Found where the game data lives, analysed bundles, catalog and media. Two web searches (English and Japanese): no game-specific tool or key | [Game layout](10-game-layout.md), [Bundles](10-game-layout.md), [Existing tooling](50-tools.md) |
| 2026-11-04 | Set up the mdBook and `AGENTS.md` | |
| 2026-11-05 | Decompiled `Assembly-CSharp.dll` to `work/src` (4,038 files). Found the server host. `AES256` is irrelevant | [Code findings](12-game-code.md) |
| 2026-11-05 | **HCA key `9182735170` found and verified** on voices. `.usm` video is masked, the same key decodes it (WannaCRI) | [Audio and video](11-audio-and-video.md) |
| 2026-11-05 | New rules in `AGENTS.md`: never delete game data, never install tooling without asking | |
| 2026-11-06 | Merged the translation writeup and checked its claims. Two XUnity details were wrong and are corrected | [XUnity setup](23-loading-into-the-game.md) |
| 2026-11-06 | Full 7z backup of all game files, verified | [Backup](91-backup-and-privacy.md) |
| 2026-11-06 | UnityPy installed on request. All story text extracted (216,033 strings). Menus found to be a server-backed web app. Stale cache report (1,016 files, 0.52 GB, nothing deleted) | [Story text](21-story-text.md), [Game layout](10-game-layout.md) |
| 2026-11-06 | You chose Python for our own tool, and Textual for a later TUI. Master data documented: 31 lists, 10,348 unique strings | [Menus and master data](22-menus-and-master-data.md), [Own tool](51-cli.md) |
| 2026-11-06 | Two privacy mistakes with the web cache, both cleaned up | [Backup and private data](91-backup-and-privacy.md) |
| 2026-11-08 | Offline server feasibility analysed (read-only, no server contact) | [Offline server](30-replacing-the-server.md) |
| 2026-11-08 | Offline server stage 1: static API analysis. The web app is only partly cached. Re-read cache after you opened more screens: 12 new files (KMF development, background change) | [API analysis](30-replacing-the-server.md) |
| 2026-11-08 | Boot sequence read from code and local data. `branchList.txt` unused, filelist can be rebuilt from `.info` files | [Boot sequence](31-boot-sequence.md) |
| 2026-11-08 | Bundle cache checked: 67,584 of 67,585 catalog bundles are valid locally. Per-account model schemas derived (names and types only) | [Boot sequence](31-boot-sequence.md), [Per-account models](32-account-models.md) |
| 2026-11-08 | Native commands mapped (224 handlers). HTTP/2 bundle client ignores the Windows certificate store. Coverage, first-run, time and enum rules documented | [Native commands](31-boot-sequence.md), [Per-account models](32-account-models.md) |
| 2026-11-08 | Action response merging, model unique keys and the battle data (start, result) read from the web code and C# | [Action responses and battle flow](33-actions.md) |
| 2026-11-08 | Decompiled code mapped: layers, scenes, battle system, story engine and presentation. Installed game checked against the backup (same, no new backup needed) | [Code map](12-game-code.md), [Battle](13-battle-system.md), [Story and presentation](14-story-engine.md), [Backup](91-backup-and-privacy.md) |
| 2026-11-08 | Git repo created. Docs reorganized by topic: old pages 01 to 09 split into 10 to 32, progress slimmed | this change |
| 2026-11-09 | With your OK, fetched the 61 missing web files and 422 images from the game server (494 requests, throttled, all 200 except 11 x 403) | [Web files and fetch log](36-web-files-and-requests.md) |
| 2026-11-09 | Closed three code analysis items: affector parameter positions for all 318 rows, battle UI and Timeline inventory, `monologue` has no text. New findings: 396 caption lines in Timeline assets (not in the story JSON), 75 strings in the `Language` table | [Battle UI, Timeline and text in the code](20-translation-plan.md), [Battle system](13-battle-system.md) |
| 2026-11-09 | Web cache cleared by mistake: damage checked against the backup, raw cache copies and all web files saved to `work/`, the 661 images that were not recoverable fetched again (all 200) | [Backup](91-backup-and-privacy.md), [Web files and fetch log](36-web-files-and-requests.md) |
| 2026-11-09 | Project-wide missing files audit (game folder, caches, file list, web files and images, master lists, docs). Nothing needed is missing | [Missing files audit](10-game-layout.md) |
| 2026-11-09 | Documentation cleanup: fetch log and cache history split out of the API analysis into a new page, stale statements fixed (progress, offline server, master data, method notes), request totals made consistent | [Web files and fetch log](36-web-files-and-requests.md), [Progress](00-progress.md) |
| 2026-11-09 | Endpoint analysis re-run over all 180 web modules: 157 of 211 endpoints have a caller (was 141), 66 page modules (was 47), 1,169 of 1,180 page model requests answerable | [API analysis](30-replacing-the-server.md), [Action responses](33-actions.md) |
| 2026-11-09 | Debug files and debug endpoints declared out of scope (server answers 403, implement by hand if ever needed) | [Missing files audit](10-game-layout.md), [Our server](40-our-server.md) |
| 2026-11-09 | Open question "text baked into images" answered for the web images by a sampled visual survey: about 620 of 2,177 images carry Japanese text | [Text baked into images](24-text-in-images.md) |
| 2026-11-09 | The English (global) version and its datamine are not pursued. Only a possible visual reference for translated images | [Progress](00-progress.md), [Text baked into images](24-text-in-images.md) |
| 2026-11-09 | Code analysis backlog items closed: the 51 Scene commands mapped, every text-bearing story command field found (10 patterns), the 281 affector codes grouped into families with parameters, debug scene reachability checked (not reachable) | [Scene commands](14-story-engine.md), [Story](14-story-engine.md), [Battle](13-battle-system.md), [Code map](12-game-code.md) |
| 2026-11-09 | SRDebugger checked: the shipped settings have `_isEnabled = false`, so the debug panel and its shortcuts cannot be opened. The Settings asset was decoded by hand from its raw bytes | [Code map](12-game-code.md) |
| 2026-11-09 | With your OK, fetched `advfontmaterialdata.bundle` (one request, 200, 3,075 bytes). Header says Unity 2019.4.31f1, not the game's 2021.3.45f2. Opened: it holds the story speaker text material (`CaptionText`) | [Missing files audit](10-game-layout.md) |
| 2026-11-09 | Tutorial code read offline (states, calls, models). New section "Our server" with overview, design and build order | [Our server](40-our-server.md), [Tutorial flow](41-tutorial-flow.md) |

Older entries name pages by their titles at the time; links point to today's pages.
| 2026-11-10 | Step 4 started: 5 of 201 announcement images fetched (all 200), the rest blocked by a permission check. Steps 5 and 9 run by mistake ("4+" misread as "4 and up"), kept on your request: all voices decoded to FLAC (81,898 files), caption lines checked against the story JSON, Unity textures surveyed for baked-in text | [Web files and fetch log](36-web-files-and-requests.md), [Audio and video](11-audio-and-video.md), [Battle UI, Timeline and text in the code](20-translation-plan.md), [Text baked into images](24-text-in-images.md) |
| 2026-11-10 | Docs cleaned up: 33 pages merged into 24, history and superseded notes removed (still in git), every page rewritten as short sections | [Introduction](README.md) |
| 2026-11-12 | Game update checked against the backup: program unchanged, 11 bundles replaced, 1 new movie (`MemorialMovie_391051`). Supplement backup made with `backup/README.txt` for users. Web app: no code change, 43 new images | [Game data](10-game-layout.md#game-updates) |
| 2026-11-12 | Events checked: no way to request ended events from the server. The web cache holds 3,974 quest definitions (old event expeditions included), all their maps are local; battle contents (waves, enemy stats) only come from `battle/start` and are not cached | [Offline server](34-events-and-quests.md) |
| 2026-11-12 | Remaining 198 announcement images fetched with your OK, all 200 | [Web files and request log](36-web-files-and-requests.md) |
| 2026-11-12 | Decided: story and event translation through a BepInEx plugin of our own, not by replacing bundles | [Story text](21-story-text.md#two-routes-into-the-game-2026-11-12) |
| 2026-11-12 | Decided: no redubbing, so decoding audio and video is only a low-priority translation option | [Progress](00-progress.md) |
| 2026-11-12 | mitmproxy chosen as the capture tool (not installed) | [Tools](50-tools.md) |
| 2026-11-12 | Offline questions worked through: 4,902 quest definitions saved without account data, 42 of 47 old expedition ids matched to story events, story battle maps of old events located (inferred), battle data sources mapped (enemy skills and waves only from `battle/start`), all 935 quest story scenes local | [Events, quests and battle data](34-events-and-quests.md) |
| 2026-11-12 | Found two complete battle start files in the game (prologue battles): the `battle/start` format is known offline. Enemy AI behaviour trees are local; `npcList` stats differ from the prologue battle values | [Events, quests and battle data](34-events-and-quests.md#battle-start-data-shipped-with-the-game-verified-2026-11-12) |
| 2026-11-12 | Battle start format and all wave event types documented from the code; navigation lines are split at ASCII commas (translation rule) | [Battle start format](35-battle-start-format.md) |
| 2026-11-12 | Docs renumbered so number ranges match the sections (10 game, 20 translation, 30 real server, 40 our server, 50 tooling); XUnity page rewritten as "Loading into the game" around BepInEx; duplicate battle data section removed from the actions page | [Introduction](README.md) |
| 2026-11-13 | All scripts folded into one CLI, `cgls` (Cyclopts, hatch and uv project `cgls-tools/`, version 0.1.0); outputs checked against the old scripts; `scripts/` removed | [Our CLI and scripts](51-cli.md) |
| 2026-11-13 | Summary of what only the server has for events and battles: per-quest battle contents, event shops and rewards | [Events, quests and battle data](34-events-and-quests.md#what-only-the-server-has-summary-2026-11-13) |
| 2026-11-13 | Found from the code that a BepInEx plugin can redirect all traffic to our server without a hosts entry or certificate (untested). Explained BepInEx and Harmony on a new page | [Replacing the server](30-replacing-the-server.md#redirect-without-the-hosts-file-bepinex), [How BepInEx and Harmony work](52-bepinex-and-harmony.md) |
| 2026-11-13 | Server project set up: config split into `pyproject.toml`, `hatch.toml`, `ruff.toml`; hatch with uv as installer; one folder per env under `.venv/`; `hatch fmt` with ruff 0.17.5 (line length 80, two-space indents); prototype code reformatted | [Our CLI and scripts](51-cli.md#our-server-offline-server) |
