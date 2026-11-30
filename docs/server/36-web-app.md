# The web app

The game's menus are a web app. Unity shows `https://app.lost-stories.net/web/index.html` in an embedded Chromium (Vuplex), and the app is built with Backbone, Underscore, jQuery and RequireJS. The master data (cards, characters, KMF, items, enemies, shops) is **not on disk**: the server sends it inside its page answers, mixed with the player's own data.

The complete web app code is local, and so is a snapshot of the master data, taken from the web view's cache. Four captures of real play hold the server's real answers for several screens.

The folders `local/work/web/webapp/` and `local/work/web/webcache-raw/` hold private data.

## How the menus get their data

1. Unity opens the web app.
2. The app requests `/api/page/<Page>` and stores the lists it gets back.
3. The page code fills its HTML templates from the stored lists.
4. For a battle, the app passes JSON to Unity, so the names in a battle also come from the server.

The master lists look global, not per account: `cardList` has 689 cards, against 106 owned. Our local copy is **a snapshot** of what this account opened: 47 page types and 47 lists (2026-11-09), extracted by `offline-server prepare webapp` (which drops the account lists) into `local/work/web/webapp/master/`. Event screens that were never opened have no data, and new events add more.

## Our copies of the web app files

The web app code is complete: all 180 JavaScript modules, 138 templates and 69 stylesheets (the debug and test files excluded). All 1,652 images the game had cached are local again, plus about 540 more fetched for screens never opened. Nothing is known to be missing; every image `announcement.json` refers to is local (2026-11-12).

The files come from four folders:

- **`local/work/web/webapp/app/web`:** the web app files extracted from the web cache (2026-11-08).
- **`local/work/web/cache-web/web`:** every `/web/` file from the raw cache copies of 2026-11-06, 2026-11-09 and 2026-11-12, with a `_manifest.tsv`.
- **`local/work/web/fetched/web`:** files fetched from the server: JavaScript, templates, stylesheets, `announcement.json`, `maintenance.json` and 1,394 images.
- **`local/work/web/webcache-raw/`:** the raw cache copies themselves (**private**: account data).

Some things worth knowing about these files:

- **HTTP 403 means "does not exist".** Twenty-one images and the debug files answered with a 111-byte `AccessDenied` body. Their names (`XXX`, `dummy`, `temp`) are placeholders. The list is in `local/work/server/offline/image_403.txt`.
- **`system/replacement.js` is not a complete file list.** Some screens load extra JSON (`maintenance.json`, `announcement.json`).
- **38 `.png` references are not needed.** They sit in three partial stylesheets that nothing loads; the real stylesheets use `.webp` versions.
- **The announcement queue** is every `image/...` path in `json/announcement/announcement.json` that is in none of the folders above.
- `js/deck/DummyArray.js` holds sample pilots and decks, useful as test data for our server.

## Every request we sent to the game's server

All of these were plain anonymous `GET` requests to `https://app.lost-stories.net/web/...` (one to `/ab/...`), each with your OK, one at a time, 2 to 3 seconds apart. **The server never answered with HTTP 429 or 5xx.** About 1,500 requests in total:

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
| 2026-11-12 | The remaining 198 announcement images (26.4 MB), 3 to 4 s apart, 22:17 to 22:31; log in `local/work/server/offline/announcement_fetch_log.tsv` | 198 | all 200 |

The captures below are different: they only recorded what the game itself sent during normal play. Nothing was sent or changed by us.

## Captures of the game's traffic

Each capture was made with your OK, during normal play through DMM Game Player, with mitmproxy ([Tools](../tooling/50-tools.md)). The recordings are private; each is also split into one request and one answer file per call (`local/work/captures/<name>/`).

- **`event1740.flows` (2026-11-14):** one battle of story event 1740 (quest `917001`) and two gacha pulls on the way. 45 requests, 22 of them API calls: `page/TopPage`, `MyPage`, `money/init`, `chat/list`, `GachaTop`, `gacha/draw` (twice), `GachaAnimation`, `GachaResult`, `QuestTop`, `EventStoryTop`, `DeckFormation`, `QuestBackground`, **`battle/start`** (41,867 bytes), **`battle/end`** and `QuestResult`. Findings: [Battle start format](../../server/docs/35-battle-start-format.md), [Events, quests and battle data](34-events-and-quests.md).
- **`training1.flows` (2026-11-15):** the training screen, then `training/start`, `immediate` and `complete` for 1, 3 and 12 hours. Findings: [Training](../../server/docs/42-training.md).
- **`gacha1.flows` (2026-11-15):** ten 10-pulls (`SELECTABLE10` on banner 1795), each followed by `GachaAnimation` and `GachaResult`; one new pilot (103028). Findings: [Gacha](../../server/docs/43-gacha.md).
- **`event1740-battles.flows` (2026-11-16):** event 1740's battles `917001` to `917003`, main story battles `424103` and `424104`, a skipped daily quest (`battle/skip`), a stamina item (`item/use`), eleven story episodes (`quest/story/end`) and seven gacha pulls; 84 API calls, split into `local/work/captures/event1740-battles/`. Findings: [Actions and state updates](../../server/docs/33-actions.md#quests-and-battles-as-captured-2026-11-14-to-16), [Gacha](../../server/docs/43-gacha.md).
- **`gacha-rates.flows` (2026-11-15):** the rates popup (`gacha/probability`) of banners 1804, 1795, 1005, 1004 and 1001, the history page `GachaHistory` and two `gacha/result/<id>`; no pulls. Findings: [Gacha](../../server/docs/43-gacha.md#rates-and-pools-captured-2026-11-15-verified).

The first capture confirmed that the setup works: the web view accepts mitmproxy's certificate from your user's certificate store, and the local capture mode `local:Vuplex WebView` catches exactly the web view. Unity, its bundle downloader and DMM stay untouched, and only the game's host is decrypted.

**How to capture** (admin PowerShell, from the project root):

```powershell
local\downloads\mitmproxy\.venv\Scripts\mitmweb.exe --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "local\work\captures\<name>.flows"
```

Then play normally through DMM Game Player, close the game and stop mitmweb. **Since 2026-11-15 mitmproxy's certificate stays in your user's certificate store** (your decision), so there is no import or removal per capture any more. While it is installed, mitmproxy's key in `%USERPROFILE%\.mitmproxy` could read your user's encrypted connections, so keep that folder private. To remove the certificate later: `certutil -user -delstore Root mitmproxy` in an admin PowerShell, then check that `Get-ChildItem Cert:\CurrentUser\Root | Where-Object Subject -match 'mitmproxy'` prints nothing. (`Remove-Item` on the store does not work: Windows needs a confirmation dialog, which PowerShell cannot show.) Contributors follow their own guide, which does remove it: [Capturing game data](../introduction/60-capturing-for-contributors.md).
