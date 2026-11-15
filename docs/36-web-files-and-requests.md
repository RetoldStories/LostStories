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

## Capturing the game's traffic (2026-11-14)

With your OK, one session of normal play through DMM was captured with mitmproxy ([Tools](50-tools.md)): one battle of story event 1740 (quest `917001`), plus gacha pulls on the way.

**How:**

1. Once: start `tools\mitmproxy\.venv\Scripts\mitmdump.exe` and stop it (creates its CA in `%USERPROFILE%\.mitmproxy`), then trust the CA for your user only: `Import-Certificate -FilePath "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer" -CertStoreLocation Cert:\CurrentUser\Root`.
2. Admin PowerShell, from the project root: `tools\mitmproxy\.venv\Scripts\mitmweb.exe --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "work\captures\<name>.flows"`. Local mode catches only the web view processes; Unity, its bundle downloader and DMM stay untouched, and only the game host is decrypted.
3. Play normally through DMM Game Player. Close the game, stop mitmweb.
**Since 2026-11-15 the mitmproxy CA stays in your user store** (`Cert:\CurrentUser\Root`) for future captures (your decision). No import or removal per capture any more. While it is installed, mitmproxy's key in `%USERPROFILE%\.mitmproxy` could read your user's TLS connections: keep that folder private. Removing it later: `certutil -user -delstore Root mitmproxy` (admin), then check with `Get-ChildItem Cert:\CurrentUser\Root | Where-Object Subject -match 'mitmproxy'`.

4. (Until 2026-11-15) Remove the CA: `certutil -user -delstore Root <thumbprint>` and confirm the dialog (thumbprint: `Get-ChildItem Cert:\CurrentUser\Root | Where-Object Subject -like '*mitmproxy*'`). `Remove-Item` on the store fails: Windows needs a confirmation dialog to delete a root certificate, which PowerShell cannot show.

**Result (verified):** the web view accepted the CA from the user store, and `local:Vuplex WebView` matched the web view. 45 requests, all to `app.lost-stories.net`, 22 of them API calls: `page/TopPage`, `MyPage`, `money/init`, `chat/list`, `GachaTop`, `gacha/draw` (twice), `GachaAnimation`, `GachaResult`, `QuestTop`, `EventStoryTop`, `DeckFormation`, `QuestBackground`, **`battle/start`** (41,867 bytes), **`battle/end`**, `QuestResult`. Capture: `work/captures/event1740.flows`; the `battle/start` and `battle/end` request and answer bodies: `work/captures/event1740/` (all private). Findings: [Battle start format](../offline-server/docs/35-battle-start-format.md), [Events, quests and battle data](34-events-and-quests.md).

No requests were sent or changed by us: the capture only recorded what the game sent.

**Second capture, training (2026-11-15, your OK, same steps):** `work/captures/training1.flows` (private), with requests and answers split into `work/captures/training1/`. 14 API calls: `TopPage`, `MyPage`, `money/init`, `chat/list`, `TrainingTop`, then `training/start`, `immediate` and `complete` for 1, 3 and 12 hours. The CA was imported for it and removed afterwards. Findings: [Training](../offline-server/docs/42-training.md).

**Third capture, gacha (2026-11-15, your OK, same steps):** `work/captures/gacha1.flows` (private), split into `work/captures/gacha1/`. 31 API calls: `GachaTop`, then ten `gacha/draw` (`SELECTABLE10` on banner 1795), each followed by `GachaAnimation` and `GachaResult`. One new pilot (103028). CA imported for it and removed afterwards (checked). Findings: [Gacha](../offline-server/docs/43-gacha.md).

**Fourth capture, gacha rates (2026-11-15, your OK):** `work/captures/gacha-rates.flows` (private), split into `work/captures/gacha-rates/`. The rates popup (`gacha/probability`) of banners 1804, 1795, 1005, 1004 and 1001, the history page `GachaHistory` and two `gacha/result/<id>`; no pulls. The CA stayed in the store (your decision). Findings: [Gacha](../offline-server/docs/43-gacha.md#rates-and-pools-captured-2026-11-15-verified).

## Notes

- **HTTP 403 means "does not exist".** 21 images and the debug files answered with a 111-byte `AccessDenied` body. Their names (`XXX`, `dummy`, `temp`) are placeholders. List: `work/offline/image_403.txt`.
- **`system/replacement.js` is not a complete file list.** Some screens load extra JSON (`maintenance.json`, `announcement.json`).
- **38 `.png` references are not needed.** They sit in three partial stylesheets that nothing loads. The real stylesheets use `.webp` versions.
- **The announcement queue** is every `image/...` path in `json/announcement/announcement.json` that is in none of the three folders above.
- `js/deck/DummyArray.js` holds sample pilots and decks, useful as test data for our server.
