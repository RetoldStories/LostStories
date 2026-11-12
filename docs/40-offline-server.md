# Offline server: feasibility and API

Updated 2026-11-12. Audience: you and Claude. Related: [Boot sequence and transport](42-boot-sequence.md), [Account models](43-account-models.md), [Action responses](45-actions-and-battle.md), [Our server: design](60-server-overview.md).

**Question:** can a local server replace `app.lost-stories.net`, so the game runs offline? Answered from the code only. No request was sent for this analysis.

## Answer

**Yes in principle. The redirect is easy, the work is the server logic.**

| Makes it easier | Makes it harder |
|---|---|
| One host for everything (API, web app, downloads) | The real server holds all game logic and state |
| No certificate pinning in the managed code | `POST` responses were never cached, so their shape must be rebuilt from the code that reads them |
| All content is local: bundles, story, voices, video, the complete web app | Master data is a snapshot, and event screens never opened have none |
| Battles run in the client, so the server needs no battle logic | |
| Login is not checked by the game server (see below) | |

## Hosts

| Host | Used for | Offline |
|---|---|---|
| `app.lost-stories.net` | `/web/*`, `/api/*`, `/ab/...` (catalog, file list, bundles) | **Redirect to our server** (hosts file plus a local certificate) |
| `sdk-gameplayer.dmm.com` | Hourly login check | Not needed. Its callbacks are empty, so a failure changes nothing |
| `submit.backtrace.io`, AWS | Crash reports, push notifications | Not needed. Nothing at boot waits for them |

## DMM launcher

- The game needs three launcher arguments: `/access_token=`, `/viewer_id=`, `/onetime_token=`. Without them it shows "DMM GAMES PLAYERから起動して下さい。" and quits.
- The arguments are **not validated**. Only their presence is checked, and `viewer_id` must be a number.
- **Simplest offline start (no patch):** run `ロススト.exe /access_token=x /viewer_id=1 /onetime_token=y`. A BepInEx plugin or a DLL edit can remove the check permanently.
- **Never** start the game through the DMM launcher while the hosts file points at a local server.

## How the web app talks to the server

Verified in `ajaxControl.js`, `apiPathMapping.js`, `TopPage.js`:

- **Identity travels in headers** on every request: `X-Viewer-Identity` and `X-Onetime-Token` (DMM values), `X-User-Identity` (the game's own `snsUserId`), plus app version and device headers. There is no DMM login call. `/auth/login` is only for linking Apple or Google accounts.
- **First start:** with no user, the title page plays the prologue and posts `user/create`. The server returns `user.snsUserId`, which Unity stores encrypted and the app sends from then on.
- **Pages:** `GET /api/page/<Page>?value=<model ids>`. The response is a JSON object keyed by model id, plus `currentTime` and `resultCode`. The app stores the models and reuses them.
- **Actions** (`POST`) return the changed model rows, which the app merges ([Action responses](45-actions-and-battle.md)).
- **Errors:** `resultCode: "error"` with `title` and `errorTxt` shows a popup. `"maintenance"` opens the maintenance screen. HTTP 429 or 5xx shows a congestion popup.
- Logging endpoints (`/system/*`) need only an empty `200`.

## Endpoints and models (tables in `work/offline/`, private)

`scripts/api_endpoints.py` over all 180 web modules (2026-11-09):

- **211 endpoints**, 157 with a caller in the web code. Without one: 32 debug paths and 22 others. Largest groups: `guild` 23, `gameUser` 15, `challenge` 15, `knightmareFrame` 13, `card` 10, `arena` 10.
- **72 models:** 27 master lists (same for everyone) and 45 per-account models ([Account models](43-account-models.md)).
- **66 page modules.** 1,169 of their 1,180 model requests can be answered from local data. The 11 others belong to event and guild screens never opened.
- **Server time decides the content.** 40 web modules read the server's `currentTime`, which selects events, banners and schedules. Our server should report a **fixed date from the snapshot** so the cached data stays consistent.

## Events and quests

Moved to [Events, quests and battle data](47-events-and-quests.md): what the server hands out for old and running events, the 4,902 local quest definitions, the maps of old events, and where battle data comes from.

## Still open (needs a live test, your OK)

1. Start the game against our server: hosts entry, local certificate, launcher arguments.
2. The real `POST` responses: only a traffic capture of the live server would show them.
3. Whether the web view (Chromium) trusts a local certificate.
