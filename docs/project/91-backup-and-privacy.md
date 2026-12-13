# Backup and private data

This page describes the backups of the game files and how to restore them, and which data in this project is private and must never be shared.

## Backup of the game files

**Deleted 2026-12-05 (your decision):** the three archives below (`codegeass-game-files-2026-11-06.7z` and the two supplements) were deleted after the [complete backup of 2026-12-05](#complete-backup-of-2026-12-05-the-one-to-hand-out) was made, checked and copied to a second drive (`D:\geass-backup`, volume hashes verified). Their web view data of 2026-11-06 to 2026-11-16 is only in the raw cache copies in `data/sources/webcache/`. The rest of this section is history: the two `.tsv` lists and the `.log` stay in `data/backup/`, and the old `README.txt` there describes archives that no longer exist.

The old backups covered **all three game locations**: the installed game and all downloaded content (media, catalogs, bundle cache, web view cache), including private web view data.

| File | Content |
|---|---|
| `codegeass-game-files-2026-11-06.7z` | Full backup, details below |
| `codegeass-update-2026-11-12.7z` | Supplement: only files added or changed by 2026-11-12. Works only on top of the full backup |
| `codegeass-update-2026-11-12.tsv` | Every difference to the full backup, including removed files |
| `codegeass-update-2026-11-16.7z` | Supplement: every file added or changed by 2026-11-16, before that day's game patch. Replaces the one of 2026-11-12 for a restore |
| `codegeass-update-2026-11-16.tsv` | Its list of differences |
| `README.txt` | Instructions for a user: contents, test, restore |

**Restore** = unpack the full backup, then the newest supplement into the same folder with overwrite (`-aoa`), then move the three folders to their places. Step by step in `data/backup/README.txt`, locations in [Game data](../game/10-game-layout.md#the-three-locations).

**After a game update** (close the game first, no locked files allowed):

1. `7z l -slt -sccUTF-8 <full backup> > listing.txt`, then `python -I -X utf8 .claude/skills/game-backup/backup.py compare listing.txt <diff.tsv>` (the `game-backup` skill; it was `cgls backup compare` until 2026-12-05). Compares by size and CRC32 against the full backup, about 5 minutes.
2. Copy the list to `data/backup/codegeass-update-<date>.tsv`, then `... backup.py supplement <that tsv> data/backup/codegeass-update-<date>.7z`. Packs the added and changed files plus the list, without copying them first, and tests the archive.
3. Add the new archive to `data/backup/README.txt` and this page.

Each supplement is relative to the full backup, so it also holds the files of earlier supplements. Only the newest one is needed for a restore. If supplements grow large, make a new full backup.

### Full backup (2026-11-06)

| Item | Value |
|---|---|
| Size | 26,098,786,626 bytes (24.31 GB), from 29.5 GB of game data |
| Content | 78,084 files, 633 folders: `codegeass`, `ロススト`, `dmm_ロススト` |
| SHA-256 | `74D4CB6D014867DF6D2D92A3571BC3268A55624D004B5E97C76764FFACA4C902` |
| Checked | `7z t` passed on 2026-11-06, 2026-11-08 and 2026-11-09. Paths, sizes and 24 sample hashes match the source. A full restore was not tried |

### Update of 2026-11-12

The game update changed only downloaded content: 11 small bundles, 1 new movie and the catalogs ([Game updates](../game/10-game-layout.md#game-updates)). The program is identical to the full backup. Backed up in the supplement (made with the game closed):

| Item | Value |
|---|---|
| Size | 66,111,736 bytes (63 MB), from 178 MB of files |
| Content | 373 game files (1 in `codegeass`, 355 in `ロススト`, 17 in `dmm_ロススト`) plus the difference list |
| SHA-256 | `A6616CB4E4428AC7C1FA411ADBD85E9B278D67CC6B2EF206F58068F5C97EC823` |
| Checked | `7z t` passed on 2026-11-12. CRC of `MemorialMovie_391051.usm` matches the source |

### Update of 2026-11-16

A game patch came out on 2026-11-16. Before it was applied, the backup was checked against the installed game: **no game content had changed since 2026-11-12.** Only session data from running the game on this PC for the captures (2026-11-13 to 15) was new: the web view's profile and cache (131 files, private), the logs, 4 analytics files and the two cache index files (`asset-bundle-hash.csv`, `__info`). No bundle was added or changed. Backed up in a new supplement (made with the game closed):

| Item | Value |
|---|---|
| Size | 91,589,891 bytes (87 MB), from 209 MB of files |
| Content | 481 game files (1 in `codegeass`, 463 in `ロススト`, 17 in `dmm_ロススト`) plus the difference list; 11 files are listed as removed |
| SHA-256 | `7E8D007E11FAB90A79E03721F6AB70A3184A298436BF7266BA723C7361784E88` |
| Checked | `7z t` passed on 2026-11-16. CRC of `asset-bundle-hash.csv` matches the source |

### The patch applied (2026-11-18)

You started the game on 2026-11-18 to apply the patch. **It changed no game content** (verified 2026-11-18, read-only):

- The game deleted and downloaded again all 8,766 files in `ロススト\raw_data` (7.46 GB on disk, written 09:28:28 to 09:32:35), which matches the roughly 6 GB download you saw. Their content is byte-identical to before: the SHA-256 manifest made afterwards (`data/research/game/manifests/game-manifest-2026-11-18.tsv.gz`, started 09:36:32, after the game had closed) equals the one of 2026-11-17 for every one of the 77,660 game files.
- The only changed game file is the download index `asset-bundle-hash.csv`: the same 68,869 lines in a different order (compared with its copy from the 2026-11-16 supplement, in `data/research/updates/patch-2026-11-18/`).
- No bundle in `dmm_ロススト` and no file of the installed program changed (`ロススト.exe` still from 2026-10-04).
- New besides that: only logs and analytics files.

So the backup (full backup plus the 2026-11-16 supplement) still holds the current game content, and no new supplement is needed. What the patch changed, if anything, would be on the server's side (its data and web app), which reaches this PC only through the web cache.

### Complete backup of 2026-12-05 (the one to hand out)

Made on 2026-12-05, the last day before the server shutdown, with the game closed and before the developer's final update. It is self-contained and replaces the full backup and both supplements as the backup of the **game content** (verified below). `data/backup/README-complete-2026-12-05.txt` has the restore steps for a user.

| Item | Value |
|---|---|
| Files | `codegeass-complete-2026-12-05.7z.001` to `.007` (7 volumes of 4 GiB), hashes in `codegeass-complete-2026-12-05.sha256`. **Deleted on 2026-12-06 at your request, from `data/backup` and from the second copy in `D:\geass-backup`**: the contributor script's backup of 2026-12-06 (`data/backup/codegeass-complete-2026-12-06.7z.*`, made by the contributor script into `contrib/` and moved here the same day because `contrib/` is tracked and zipped for contributors, `7z t` and hashes OK) has the same 77,659 files with equal size and CRC; it differs in the reordered download index `asset-bundle-hash.csv` (the game rewrites it on every start) and lacks `dmm_ロススト\__info`, which the script leaves out on purpose. The contributor script's archive is now the only copy of the complete backup. |
| Size | 26,000,839,496 bytes (25 GiB) from 29,450,535,868 bytes; 77,661 files, 611 folders; 7-Zip `-mx=1`, because the content is compressed already |
| Content | The same three folders as before (`codegeass`, `ロススト`, `dmm_ロススト`) |
| Left out | The web view (`ロススト\Vuplex.WebView`: cookies, storage, cache), crash reports (`backtrace`), analytics (`Unity`), `Player.log`, `Player-prev.log`, `debug.log`. The registry key with the account is not part of any backup. These are private or rebuilt by the game, so the archive is made to be shared (expected to hold no account data, since it is all game content; no scan for account data was made) |
| Program build | `ロススト.exe` and `Assembly-CSharp.dll` of 2026-10-04, `UnityPlayer.dll` of 2026-03-11, version 1.6.11 (SHA-256 in the README) |
| Checked 2026-12-05 | `7z t` passed; a full extract into a scratch folder had all 77,661 files with the right size (sizes only, no content hashes); volume SHA-256 recorded |

**Second copy of 2026-12-07, deleted the same day (your decision):** the contributor script made another complete backup into `contrib/` (`codegeass-complete-2026-12-07.7z.*`, 01:16 to 01:20). Its 77,660 files equal the 12-06 archive's in path, size and CRC except the reordered `asset-bundle-hash.csv`; both are from before the memorial update (this PC still had `ロススト.exe` of 2026-10-04 and the catalogs of 2026-11-12). The 12-06 volumes matched their `.sha256` list on 2026-12-07, so the 12-07 copy was deleted, with `contrib/my-private-data-2026-12-07.zip` (all its 1,095 files are, identical, in `data/backup/personal-2026-12-07/my-private-data-2026-12-07.zip`, which also has the logs). `data/backup/my-private-data-2026-12-06.zip` is kept: its web view session and registry key differ from 12-07's. **Second disk copy again since 2026-12-07:** the whole `data/backup/` folder (21 files, 24.7 GB, the private zips included) was copied to `D:\geass-backup\backup\`; every file's SHA-256 equals the original's, and the seven volumes match their `.sha256` list there.

**Comparison with the older backups** (path, size and CRC, 2026-12-05): of the 78,084 files of the full backup of 2026-11-06, 77,627 are identical in the new one, 11 changed (the catalogs, `asset-bundle-hash.csv` and `__info` index files, which the game rewrites), and 446 are not in it. Those 446 are only what was left out on purpose: 433 web view files, 6 analytics files, 4 crash report files and the logs. The new archive has 24 files that the full backup lacks. The two supplements add nothing the new archive lacks, apart from the same left-out kinds and their difference lists. So the three old archives are not needed as backups of game content. They still hold the web view data of 2026-11-06 to 2026-11-16 (private); raw copies of that cache are in `data/sources/webcache/` (`backup-2026-11-06` and later copies, not compared file by file).

**What the left-out web view files and the difference lists are** (read from the archives, 2026-12-05):

- The web view data (433 files, 78 MB in the full backup) is Chromium's profile for the game's menus: 292 cached server answers and images (`Cache`), 111 compiled code files (`Code Cache`), GPU shader caches, `Local Storage` and `Session Storage` (6 small files each), the cookie database `Cookies` and `LocalPrefs.json`. The cache is where the web app files and master data came from ([The web app](../server/36-web-app.md)); cookies and storage are the account's session. It changes with every start of the game: in the supplement of 2026-11-16, 396 of its 410 changed rows and 44 of its 71 added rows are web view files.
- A difference list (`.tsv`) is not game data. It is the output of the `game-backup` skill's `compare`: one row per file with its status (`added`, `changed`, `removed`), path, size and modification time in the backup and on the live disk. The one of 2026-11-16 has 492 rows (71 added, 410 changed, 11 removed). It tells which files the supplement of that date holds and was used to make it.

**Restore command (2026-12-05, contributor script 0.3.0):** `uv run collect_game_data.py --restore <first volume> --game <new install folder>` checks the volumes against the `.sha256` list, unpacks with `7z` into a staging folder next to the `LocalLow` folders and moves the three folders into place. It refuses when one of the three target folders exists. Tested on 2026-12-05 against a scratch profile (`USERPROFILE` redirected): hashes checked, 77,661 files restored, three folders in place, staging folder gone. **Backup command (2026-12-05, script 0.4.0):** `--backup <folder> [--game <install folder>]` packs the files that `included()` defines as game content (the same definition the manifest uses) into `codegeass-complete-<date>.7z.001`... with 7-Zip (`-mx=1`, 4 GiB volumes), tests them and writes the `.sha256` list that `--restore` reads. It reaches the three folders through temporary junctions (nothing is copied; only the junctions are removed). Tested on 2026-12-05 against the real folders into a scratch folder: 77,660 files (one fewer than the hand-made archive, the root `__info` of the bundle cache that `included()` leaves out), `7z t` passed, three of the volumes have the same SHA-256 as the hand-made archive's. The real folders were not changed. The archive of this day was made by hand with the same method.

**Private backup of the player's own data (2026-12-05, script 0.5.0):** `--backup-personal <folder> [--with-logs]` writes `my-private-data-<date>.zip` with the web view profile (`ロススト\Vuplex.WebView`: cookies, session), the registry key `HKCU\Software\dmm\ロススト` (exported with `reg export`; holds the encrypted `snsUserId` and the viewer-id hash) and `README-PRIVATE.txt`; with `--with-logs` also `Player.log`, `Player-prev.log`, `backtrace` and `Unity`. It is a separate file from `send-me.zip` and is never used by the collector; the command refuses a folder that holds a `send-me.zip`, and the collector's closing note says to send only `send-me.zip`. `--restore-personal <zip>` puts it back and refuses when any target folder or the registry key exists. Tested 2026-12-05: backup of the real profile (754 entries, 185 MB; `--with-logs` adds the four log items), refusal next to a `send-me.zip`, restore into a redirected profile (752 files), second restore refused, restore of a zip with the registry entry refused because the key exists. **Not tested: the `reg import` itself** (it would write into this PC's real registry); it runs only when the key is absent.

**After the final update (expected 2026-12-06, unverified):** you expect the developer to push a last update that disables everything except story and archives, most likely as a program update. A program update would replace the install folder; it cannot reach the offline server, which never forwards requests to the real one (verified in the server code, [Boot sequence](../../server/docs/31-boot-sequence.md)). Players must not start the game from the Player (README of the backup). Do not merge contributions or web cache copies made after the update without checking that their `catalog.hash` is still `6dd9f65d40bc0794edb7412df3dbb907`.

## Web cache cleared by mistake (2026-11-09)

The Chromium web cache was cleared by accident. Everything else was unharmed. The cache was **not restored** (the game rebuilds it). Everything useful from it is in the project:

- `data/sources/webcache/` holds raw copies of the cache from the backup and from after the clear (**private**, account data).
- `data/build/web-files/web/` holds every web file from both copies.
- The 661 images that existed nowhere else were fetched again from the server with your OK ([The web app](../server/36-web-app.md)).

## Private data (do not share)

| Where | Why |
|---|---|
| `data/backup/` | Contains the web view's cookies, local storage and cached responses with account data |
| `data/build/webapp/`, `data/sources/webcache/` | Taken from the web cache. Account lists are filtered out of `data/build/webapp/`, but it is not fully reviewed |
| `LocalLow\dmm\ロススト\Vuplex.WebView` | The original source |
| `data/sources/captures/` | Traffic captures of the real game (2026-11-14): tokens, account ids, the account's deck and items |

The project's data is not in the repository at all but in the folder `data/` next to it ([The data folder](../tooling/54-data-folder.md)); before 2026-12-13 it was the folder `local/` inside the repository, which Git ignored.

## Mistakes to remember

- 2026-11-06: a script copied the whole web view folder, including cookies, into `data/`. Nothing was printed, and the copy was removed.
- 2026-11-06 and 2026-11-08: the extraction filter let through two kinds of lists with other players' or the account's own data (`itemRequestList`, `closedUser*`). They were deleted and the filter fixed.
- 2026-11-09: the web cache was cleared (see above).
