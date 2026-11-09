# Backup and private data

Date: 2026-11-06, updated 2026-11-08. Audience: you and Claude. Related: [Progress](00-progress.md), [Game layout](10-game-layout.md), [Menus and master data](22-menus-and-master-data.md).

## Backup of the game files (verified 2026-11-06)

`backup/codegeass-game-files-2026-11-06.7z` holds a snapshot of all three game locations. Do not delete it casually, and do not share it.

| Item | Value |
|---|---|
| Size | 26,098,786,626 bytes (24.31 GB), from 29,531,345,058 bytes of game data |
| Content | 78,084 files and 633 folders |
| Top-level folders on restore | `codegeass` (`D:\Games\codegeass`), `ロススト` (`LocalLow\dmm\ロススト`), `dmm_ロススト` (`LocalLow\Unity\dmm_ロススト`) |
| Settings | `7z a -t7z -mx=1 -ms=off -mtc=on` |
| SHA-256 | `74D4CB6D014867DF6D2D92A3571BC3268A55624D004B5E97C76764FFACA4C902` |

- Verified: `7z t` passes, every path and size matches the source, and 24 extracted sample files match the source by hash. A full restore was not done.
- It is a snapshot, so later game updates are not in it. The game ran around 14:36 to 14:38 on 2026-11-06, after the backup. That added 7 files (web cache, analytics) and changed logs in `LocalLow\dmm\ロススト`.
- The `.log` beside the archive lacks the final exit-code lines because of a harmless script error. 7-Zip's own "Everything is Ok" lines are in it.

### Re-check on 2026-11-08 and 2026-11-09 (read-only)

- **Integrity:** `7z t` on the archive passed again: "Everything is Ok", 78,084 files, 633 folders, 29,531,345,058 bytes uncompressed, 26,098,786,626 bytes compressed, exit code 0. Nothing in `backup/` was changed.
- **Is the installed game newer?** No. `ロススト.exe`, `ロススト_Data/Managed/Assembly-CSharp.dll` and `ロススト_Data/globalgamemanagers` have the same size and modification date (2026-10-04) as in the archive, and the same CRC (`C5CEADEF`, `9E965199`, `10363C49`). In the game folder only `debug.log` changed after the backup. **So no new backup was made** (your rule: make one alongside the old one only if the installed game is newer).
- **What changed after the backup (420 files in `LocalLow\dmm\ロススト`, 1 in the Unity cache):**
  - 400 files in `Vuplex.WebView/chromium-cache` (web cache, 113 MB), plus logs.
  - 10 new files in `raw_data/Sound` (12.9 MB): sound the game downloaded when the BGM screen was opened. This is new user data, not a game update.
  - `asset-bundle/asset-bundle-hash.csv` was rewritten, and one 24-byte file appeared in the Unity cache.
- A new backup would only be needed for a game update, or if you want those 10 sound files and the newer cache preserved.

## Web cache cleared by mistake (2026-11-09)

Audience: you and Claude. You cleared the web cache by accident. Checked read-only against the backup the same day (game running at the time, nothing in the game folders was touched).

**Damage (verified):**
- **Only the Chromium web cache was affected**: `LocalLow\dmm\ロススト\Vuplex.WebView\chromium-cache`. Now 173 files (14.5 MB) instead of 433 (78 MB in the backup). The game was started after the clear and re-cached 493 web files.
- **Everything else matches the backup:** `raw_data` (8,774 files = 8,764 in the backup plus the 10 sound files from 2026-11-08, no missing file, no size change), `asset-bundle`, `com.unity.addressables` and `backtrace`. Only 4 tiny Unity analytics files (1,114 bytes) are gone, not worth restoring.

**What a restore from the backup brings back (backup of 2026-11-06, the web cache part extracted to a scratch folder and inventoried, `Cache` only, no `Cookies` or storage):**

| | Before the clear | In the backup | Not in the backup |
|---|---|---|---|
| Cached images | 1,652 | 967 | 685 (cached on 2026-11-07 and 08, mostly `user` 210, `common` 159, `navi` 79, `quest` 71) |
| Cached `/api/page/*` page names | 47 | 24 | 23 (for example `ArenaTop`, `ItemTop`, `SideQuestTop`, `CostumeTop`) |

- The web app files (JS, HTML, CSS) and the master lists from the later sessions are **not lost**: they were extracted to `work/webapp/` on 2026-11-08. Image bodies were never extracted, so **684 of the 685 images existed nowhere else** (1 was in `work/fetched`). They can be fetched again from the server (needs your OK) or re-cached by opening those screens in the game.
- A blockfile cache cannot be merged. A restore **replaces** the `Cache` folder. The game must be closed first (it holds the files open).

**Decision (2026-11-09): the live cache was not restored.** The game only uses it as a speed-up and already re-created it. What we need from it is now in the project:
- `work/webcache-raw/backup-2026-11-06/Cache` (292 files, 76,665,464 bytes, from the backup) and `work/webcache-raw/live-2026-11-09/Cache` (85 files): raw copies of both `Cache` folders. **Private**, they hold account data. Never printed.
- `work/cache-web/web/`: every cached `/web/` file of both copies (991 images plus JS, HTML, CSS, JSON), made with `scripts/webcache_files.py`, with `_manifest.tsv`. Two cached "images" were the server's 111-byte `AccessDenied` answer and were removed.
- **988 of the 1,652 pre-clear images were recovered from the copies. The other 661 were fetched again from the game's server** on 2026-11-09 (with your OK, one request at a time, 3 s apart, all HTTP 200, 26.5 MB) into `work/fetched/web/image/`. Nothing is missing from the pre-clear list any more except the known 403 files.

## Private data (do not share)

| Where | Why |
|---|---|
| `backup/` | The web view folder inside holds `Cookies`, local storage and cached API responses with account data (found 2026-11-06) |
| `work/webapp/` | Extracted from the web cache. Account lists are filtered out, but it is not fully reviewed |
| `LocalLow\dmm\ロススト\Vuplex.WebView` | The original source of the above |

Git ignores `work/`, `tools/`, `backup/` and `book/` (see `AGENTS.md` section 4).

## Mistakes to remember (2026-11-06)

- A script copied the whole `chromium-cache` folder to `work/webcache`, including `Cookies` and `LocalPrefs.json`. Nothing from them was printed. The copy was removed, and later scripts copied only `Cache` and removed that too. The originals were not touched.
- The first filter saved `itemRequestList`, which holds other guild members' data. Only its field names and a character count were displayed. The file was deleted and the filter fixed and rechecked.
