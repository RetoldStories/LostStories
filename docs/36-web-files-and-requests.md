# Web files and server request log

Updated 2026-11-10. Audience: you and Claude. Related: [Menus and master data](22-menus-and-master-data.md), [Game data](10-game-layout.md), [Backup and private data](91-backup-and-privacy.md).

This page records where the web app files came from and **every request sent to the game's server**.

## Current state

- **The web app code is complete locally:** 180 of 180 JS modules, 138 of 138 templates, 69 of 69 CSS files (the debug and test files excluded).
- **Images:** all 1,652 images the game had cached are local again, plus about 540 more fetched for screens never opened.
- **Missing:** nothing known. All images referenced by `announcement.json` are local (2026-11-12).

| Folder | Content |
|---|---|
| `work/webapp/app/web` | Web app files extracted from the web cache (2026-11-08) |
| `work/cache-web/web` | Every `/web/` file from the raw cache copies (2026-11-06, 2026-11-09, 2026-11-12), with `_manifest.tsv` |
| `work/fetched/web` | Files fetched from the server: JS, templates, CSS, `announcement.json`, `maintenance.json`, 1,394 images |
| `work/webcache-raw/` | Raw cache copies (**private**, account data) |

## Every request sent to the game's server

All were plain anonymous `GET` requests to `https://app.lost-stories.net/web/...` (one to `/ab/...`), with your OK, one at a time, 2 to 3 seconds apart. **No HTTP 429 or 5xx was ever returned.**

| Date | What | Requests | Result |
|---|---|---|---|
| 2026-11-08 | Maintenance screen: 3 files, `maintenance.json`, one image | 5 | all 200 |
| 2026-11-08 | 18 templates, JS and CSS files | 18 | all 200 |
| 2026-11-08 | Images, stopped on request | about 115 | 108 × 200, 8 × 403 |
| 2026-11-09 | 61 missing JS, template and CSS files, 433 images | 494 | 483 × 200, 11 × 403 |
| 2026-11-09 | `json/announcement/announcement.json` (125 announcements) | 1 | 200 |
| 2026-11-09 | 661 images lost when the web cache was cleared | 661 | all 200 |
| 2026-11-09 | Debug files `Backdoors.css`, `Backdoors.js` | 2 | both 403, stopped |
| 2026-11-09 | `advfontmaterialdata.bundle` | 1 | 200 |
| 2026-11-10 | Announcement images, first batch (the rest was blocked by a permission check) | 5 | all 200 |
| 2026-11-12 | Remaining 198 announcement images (26.4 MB), 3 to 4 s apart, 22:17 to 22:31. Log: `work/offline/announcement_fetch_log.tsv` | 198 | all 200 |
| | **Total** | **about 1,500** | |

## Notes

- **HTTP 403 means "does not exist".** 21 images and the debug files answered with a 111-byte `AccessDenied` body. Their names (`XXX`, `dummy`, `temp`) are placeholders. List: `work/offline/image_403.txt`.
- **`system/replacement.js` is not a complete file list.** Some screens load extra JSON (`maintenance.json`, `announcement.json`).
- **38 `.png` references are not needed.** They sit in three partial stylesheets that nothing loads. The real stylesheets use `.webp` versions.
- **The announcement queue** is every `image/...` path in `json/announcement/announcement.json` that is in none of the three folders above.
- `js/deck/DummyArray.js` holds sample pilots and decks, useful as test data for our server.
