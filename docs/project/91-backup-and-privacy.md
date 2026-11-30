# Backup and private data

This page describes the backups of the game files and how to restore them, and which data in this project is private and must never be shared.

## Backup of the game files

The backup covers **all three game locations**: the installed game and all downloaded content (media, catalogs, bundle cache, web view cache). Do not delete it, and do not share it. `local/backup/README.txt` tells a user what each archive holds and how to check and restore it.

| File | Content |
|---|---|
| `codegeass-game-files-2026-11-06.7z` | Full backup, details below |
| `codegeass-update-2026-11-12.7z` | Supplement: only files added or changed by 2026-11-12. Works only on top of the full backup |
| `codegeass-update-2026-11-12.tsv` | Every difference to the full backup, including removed files |
| `codegeass-update-2026-11-16.7z` | Supplement: every file added or changed by 2026-11-16, before that day's game patch. Replaces the one of 2026-11-12 for a restore |
| `codegeass-update-2026-11-16.tsv` | Its list of differences |
| `README.txt` | Instructions for a user: contents, test, restore |

**Restore** = unpack the full backup, then the newest supplement into the same folder with overwrite (`-aoa`), then move the three folders to their places. Step by step in `local/backup/README.txt`, locations in [Game data](../game/10-game-layout.md#the-three-locations).

**After a game update** (close the game first, no locked files allowed):

1. `7z l -slt -sccUTF-8 <full backup> > listing.txt`, then `cgls backup compare listing.txt <diff.tsv>`. Compares by size and CRC32 against the full backup, about 5 minutes.
2. Copy the list to `local/backup/codegeass-update-<date>.tsv`, then `cgls backup supplement <that tsv> local/backup/codegeass-update-<date>.7z`. Packs the added and changed files plus the list, without copying them first, and tests the archive.
3. Add the new archive to `local/backup/README.txt` and this page.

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

- The game deleted and downloaded again all 8,766 files in `ロススト\raw_data` (7.46 GB on disk, written 09:28:28 to 09:32:35), which matches the roughly 6 GB download you saw. Their content is byte-identical to before: the SHA-256 manifest made afterwards (`local/work/game/manifests/game-manifest-2026-11-18.tsv.gz`, started 09:36:32, after the game had closed) equals the one of 2026-11-17 for every one of the 77,660 game files.
- The only changed game file is the download index `asset-bundle-hash.csv`: the same 68,869 lines in a different order (compared with its copy from the 2026-11-16 supplement, in `local/work/updates/patch-2026-11-18/`).
- No bundle in `dmm_ロススト` and no file of the installed program changed (`ロススト.exe` still from 2026-10-04); the DMM Game Player still records version 1.6.11.
- New besides that: only logs and analytics files.

So the backup (full backup plus the 2026-11-16 supplement) still holds the current game content, and no new supplement is needed. What the patch changed, if anything, would be on the server's side (its data and web app), which reaches this PC only through the web cache.

## Web cache cleared by mistake (2026-11-09)

The Chromium web cache was cleared by accident. Everything else was unharmed. The cache was **not restored** (the game rebuilds it). Everything useful from it is in the project:

- `local/work/web/webcache-raw/` holds raw copies of the cache from the backup and from after the clear (**private**, account data).
- `local/work/web/cache-web/web/` holds every web file from both copies.
- The 661 images that existed nowhere else were fetched again from the server with your OK ([The web app](../server/36-web-app.md)).

## Private data (do not share)

| Where | Why |
|---|---|
| `local/backup/` | Contains the web view's cookies, local storage and cached responses with account data |
| `local/work/web/webapp/`, `local/work/web/webcache-raw/` | Taken from the web cache. Account lists are filtered out of `local/work/web/webapp/`, but it is not fully reviewed |
| `LocalLow\dmm\ロススト\Vuplex.WebView` | The original source |
| `local/work/captures/` | Traffic captures of the real game (2026-11-14): tokens, account ids, the account's deck and items |

Git ignores `local/`, which holds `work/`, `backup/`, `contributions/`, `book/` and `downloads/`.

## Mistakes to remember

- 2026-11-06: a script copied the whole web view folder, including cookies, into `local/work/`. Nothing was printed, and the copy was removed.
- 2026-11-06 and 2026-11-08: the extraction filter let through two kinds of lists with other players' or the account's own data (`itemRequestList`, `closedUser*`). They were deleted and the filter fixed.
- 2026-11-09: the web cache was cleared (see above).
