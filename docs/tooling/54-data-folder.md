# The data folder

The project's data is not in the repository. It lives in a folder of its own, `data/`, next to the repositories: on the maintainer's PC `G:\Code Geass\data\` beside `G:\Code Geass\legacy\`, and for anyone who follows the README `LostStories\data\` beside `LostStories\legacy\`. It holds everything this project makes or copies: decompiled code, extracted game data, copies of the game's web cache, the data our server reads, recordings, what contributors send, backups and third-party tools. It is not a repository, so nothing in it can end up on GitHub by mistake.

The rule that applies to all of it: **the game folders are never changed, and nothing under `data/` is the original.** Everything here is a copy or something we derived, so most of it can be rebuilt. The exceptions are the recordings, the contributions and the backups, which cannot be made again now that the real server is gone.

The folder replaced `local/` inside the repository on 2026-12-13 (your decision), when the repository moved into `legacy/` for the [repository split](../project/96-repository-split.md). It is grouped by role, so that it follows the planned data flow: private sources, from which `cgls` builds the game data, which is handed out as a data pack and read by the server.

## Layout

| Folder | What it holds | Made by |
|---|---|---|
| `sources/` | **Private input**, never shared: what the game data is built from | |
| `sources/captures/` | Recordings of the game's traffic, split per call | by hand, with permission ([Web app](../server/36-web-app.md#captures-of-the-games-traffic)), split with the `split-flows` skill |
| `sources/webcache/` | Raw copies of the game's web cache (`Cache` folder only), one per date. Holds account data | by hand |
| `sources/fetched/` | Web files fetched from the real server in 2026-11 | by hand, with permission |
| `sources/contributions/inbox/` | Packages from contributors before they are merged. Merged packages move to `D:\geass-backup\contributions\` | contributors |
| `sources/contributions/store/` | What contributors sent, each piece stored once | `cgls contrib merge` |
| `build/` | **What the server reads**, built from the sources; later the content of the data pack | |
| `build/webapp/` | The web app (`app/`) and the master lists (`master/`). Private: copied from an account's cache | `cargo manager bootstrap webapp` |
| `build/web-files/` | The other web files of the game's cache, with their manifest | `cargo manager bootstrap web-files` |
| `build/game-data/` | `quests/` (quests, chapters, missions, expedition areas), `battles.json`, `training.json`, `gacha.json`, `filelist.json` | `cargo manager bootstrap` |
| `research/` | **Analysis output**, rebuildable | |
| `research/game/` | Everything derived from the game's own files: decompiled code (`src/`, `src-other/`), the managed DLLs (`managed/`), the bundle index (`index/bundles.tsv`), story (`story/`), textures, fonts, the UI scan, file manifests (`manifests/`) | ILSpy by hand, `cgls game ...`, `cgls translation ...`, `cgls contrib manifest` |
| `research/tables/` | Analysis tables: endpoints, models, pages, affectors, battle UI classes, captions, strings, the field schemas | `cgls game ...`, `cgls server ...`, `cgls translation ...` |
| `research/image-review/` | Contact sheets of the web images | `cgls translation image-sheets` |
| `research/updates/` | One folder per game update: what changed against the backup | by hand |
| `server/` | **One installed server** | |
| `server/certs/` | Our certificate authority and the server certificate with their keys. Private | `cargo manager certs` |
| `outbox/` | **Things to hand out** | |
| `outbox/contrib-package/` | The folder to hand to contributors (script, README, lists) | `cgls contrib pack` |
| `outbox/testers/` | What testers get privately, such as the battle data zip | by hand |
| `outbox/vm/transfer/` | The three zips of the game copy for the test VM | `cgls server vm game` |
| `outbox/packs/` | Data packs (planned, empty) | |
| `backup/` | The complete game backup, the private backups, and older backup lists | the contributor script, by hand |
| `downloads/` | Third-party tools (BepInEx, mitmproxy, UnityPy, vgmstream, ...) and tools of other groups that we analysed | by hand, with your OK |

The server's settings (`server.toml`) and what it writes while it runs (accounts, logs, its database) are still in the repository's `server/` folder, ignored by Git, because the manager looks for them there. They move to `data/server/` together with the Manager's own repository (decided 2026-12-13).

The book that `mdbook build` makes is not in the data folder: it goes to `book/` in the repository, ignored by Git.

Temporary files of one session go to the agent's scratchpad, not into the data folder. The old `scratch/` folder was emptied on 2026-12-07 and dropped with the move.

The folders under `sources/`, `build/webapp/`, `server/certs/` and `backup/` hold account data, tokens or keys. They are never shared; the sharing rules are in [Backup and private data](../project/91-backup-and-privacy.md).

## Old paths

Older log entries, issues and commits use the paths of the old `local/` folder:

| Before 2026-12-13 | Now |
|---|---|
| `local/work/captures/` | `data/sources/captures/` |
| `local/work/web/webcache-raw/` | `data/sources/webcache/` |
| `local/work/web/fetched/` | `data/sources/fetched/` |
| `local/contributions/` | `data/sources/contributions/inbox/` |
| `local/work/contributions/store/` | `data/sources/contributions/store/` |
| `local/work/web/webapp/` | `data/build/webapp/` |
| `local/work/web/cache-web/` | `data/build/web-files/` |
| `local/work/server/offline/` (what the server reads) | `data/build/game-data/` |
| `local/work/server/offline/` (the other tables) | `data/research/tables/` |
| `local/work/game/` | `data/research/game/` |
| `local/work/updates/` | `data/research/updates/` |
| `local/work/server/certs/` | `data/server/certs/` |
| `local/work/contributions/package/` | `data/outbox/contrib-package/` |
| `local/work/share/` | `data/outbox/testers/` |
| `local/work/vm/` | `data/outbox/vm/` |
| `local/backup/` | `data/backup/` |
| `local/downloads/` | `data/downloads/` |
| `local/book/` | `book/` in the repository |

Before 2026-11-21 the work folder had a flat layout; for example `local/work/offline/` became `local/work/server/offline/` then.

## Changing the layout

Add a constant to `tools/src/cgls/paths.py` for a new folder and use it in the command, rather than writing a path into a command. The server's own locations are in `server/server.toml` (`[content]`, `[prepare]`). Update this page and `data/README.md` in the same step.
