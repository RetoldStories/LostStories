# The work folder

`local/work/` holds everything this project makes or copies for analysis: decompiled code, extracted game data, copies of the game's web cache, the data our server reads, recordings, and what contributors send. It is not tracked by git (it is huge, regenerable, or private). Since 2026-11-21 it is grouped by what the content is for, instead of one flat list. The locations are defined in one place, [`tools/src/cgls/paths.py`](../../tools/src/cgls/paths.py), and the server reads its own copy of them from `server/server.toml`.

The rule that applies to all of it: **the game folders are never changed, and nothing under `local/work/` is the original.** Everything here is a copy or something we derived, so it can be rebuilt (the exceptions are the recordings and contributions, which cannot).

## Layout

| Folder | What it holds | Made by |
|---|---|---|
| `game/` | Everything derived from the game's own files | |
| `game/src/`, `game/src-other/` | The decompiled game code (`Assembly-CSharp` and the other assemblies) | ILSpy, by hand ([Game code](../game/12-game-code.md)) |
| `game/managed/` | Copies of the game's managed DLLs | by hand |
| `game/index/bundles.tsv` | The index of the asset bundles | `cgls game catalog-index` |
| `game/story/` | Story JSON copied out of the bundles, and `lines.tsv` | `cgls translation story-json`, `export` |
| `game/voice/` | Decoded voice lines (FLAC) and their manifest. Deleted on 2026-12-07 to free 18 GB (your decision; translation is on hold): run the command again when needed | `cgls translation voice` |
| `game/bundle-textures/` | Texture lists and contact sheets of bundle groups | `cgls translation textures` |
| `game/fonts/`, `game/ui-scan/` | The game's fonts, and a scan of its UI strings | by hand |
| `game/manifests/` | `game-manifest-<date>.tsv.gz`: path, size and checksum of every game content file | `cgls contrib manifest` |
| `web/` | The game's web side | |
| `web/webapp/` | The web app (`app/`) and the master lists (`master/`). Private: it was copied from an account's cache | `offline-server prepare webapp` |
| `web/cache-web/` | The web files taken from the game's web cache, with their manifest | `offline-server prepare web-files` |
| `web/fetched/` | Web files fetched from the real server in 2026-11 | by hand, with permission |
| `web/webcache-raw/` | Raw copies of the game's web cache (`Cache` folder only), one per date. Private: it holds account data | by hand |
| `server/` | What our server reads | |
| `server/offline/` | Tables and data made by the commands: quests, battles, gacha, training, the file list, the endpoint and page tables, schemas | `offline-server prepare`, `cgls game ...`, `cgls server ...` |
| `server/certs/` | Our certificate authority and the server certificate with their keys. Private | `cgls-manager certs` |
| `captures/` | Recordings of the game's traffic, split per call. Private | by hand, with permission ([Web app](../server/36-web-app.md#captures-of-the-games-traffic)) |
| `contributions/package/` | The folder to hand to contributors (script, README, lists) | `cgls contrib pack` |
| `contributions/store/` | What contributors sent, stored once each | `cgls contrib merge` |
| `updates/` | One folder per game update: what changed against the backup | by hand |
| `vm/transfer/` | The three zips of the game copy for the test VM | `cgls vm game` |
| `scratch/` | One-off experiments (audio, video and image tests, a battle start). Safe to delete when you no longer need them (emptied 2026-12-07) | by hand |

The folders marked **private** hold account data, tokens or keys. They stay out of git and are never shared; the sharing rules are in [Backup and private data](../project/91-backup-and-privacy.md).

## Changing the layout

Add a constant to `paths.py` for a new folder and use it in the command, rather than writing `local/work/...` into a command. The server's own locations are in `server/server.toml` (`[content]`, `[prepare]`). Update this page in the same commit.

The old flat layout (before 2026-11-21) is still in older log entries and commits, for example `local/work/offline/` is now `local/work/server/offline/`.
