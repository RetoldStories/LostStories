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
