# Backup and private data

Updated 2026-11-10. Audience: you and Claude. Related: [Game data](10-game-layout.md), [Web files and request log](46-web-files-and-fetch-log.md).

## Backup of the game files

`backup/codegeass-game-files-2026-11-06.7z` is a snapshot of all three game locations. Do not delete it, and do not share it.

| Item | Value |
|---|---|
| Size | 26,098,786,626 bytes (24.31 GB), from 29.5 GB of game data |
| Content | 78,084 files, 633 folders: `codegeass`, `ロススト`, `dmm_ロススト` |
| SHA-256 | `74D4CB6D014867DF6D2D92A3571BC3268A55624D004B5E97C76764FFACA4C902` |
| Checked | `7z t` passed on 2026-11-06, 2026-11-08 and 2026-11-09. Paths, sizes and 24 sample hashes match the source. A full restore was not tried |

**Is a new backup needed?** Only after a game update. The installed game is the same version as the backup (checked 2026-11-08). Since then only the web cache, logs and 10 downloaded BGM files changed.

## Web cache cleared by mistake (2026-11-09)

The Chromium web cache was cleared by accident. Everything else was unharmed. The cache was **not restored** (the game rebuilds it). Everything useful from it is in the project:

- `work/webcache-raw/` holds raw copies of the cache from the backup and from after the clear (**private**, account data).
- `work/cache-web/web/` holds every web file from both copies.
- The 661 images that existed nowhere else were fetched again from the server with your OK ([Request log](46-web-files-and-fetch-log.md)).

## Private data (do not share)

| Where | Why |
|---|---|
| `backup/` | Contains the web view's cookies, local storage and cached responses with account data |
| `work/webapp/`, `work/webcache-raw/` | Taken from the web cache. Account lists are filtered out of `work/webapp/`, but it is not fully reviewed |
| `LocalLow\dmm\ロススト\Vuplex.WebView` | The original source |

Git ignores `work/`, `tools/`, `backup/` and `book/`.

## Mistakes to remember

- 2026-11-06: a script copied the whole web view folder, including cookies, into `work/`. Nothing was printed, and the copy was removed.
- 2026-11-06 and 2026-11-08: the extraction filter let through two kinds of lists with other players' or the account's own data (`itemRequestList`, `closedUser*`). They were deleted and the filter fixed.
- 2026-11-09: the web cache was cleared (see above).
