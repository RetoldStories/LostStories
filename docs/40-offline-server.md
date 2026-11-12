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

## Events and quests: what is local (2026-11-12)

### The server cannot be asked for an ended event (read from the code, unverified against the server)

- Page requests (`/api/page/<Page>?value=<models>`) only name model lists, never an event or a date. The server picks the events by its own clock (`currentTime`). No endpoint takes an `eventId` except `multifront/map/reset`, which acts on a running event.
- The game's archive (`user/QuestArchive.js`) replays the **story** of ended events, only the episodes this account cleared (`closedUserQuestList`, private).

### Quest definitions in the web cache (verified 2026-11-12)

The server embeds a full quest definition in every `userQuestList` row: map number (`mapDataNo`), `waveIds`, enemy NPC ids, drops, open conditions, cost limits. The three raw cache copies (`work/webcache-raw/`, **private**) hold **3,974 distinct quests**:

| Group | Quests |
|---|---|
| Main story | 897 |
| Challenge, side challenge, entangle challenge | 729 |
| Expedition (permanent) | 632 |
| **Expedition areas of 46 other events**, old ones included (quest `eventId` 1004 to 1691, mostly 22 to 61 quests each) | 1,566 |
| Strategic command events (6 events) | 30 |
| Daily, entangle, other | 68 |
| Running events: expedition `1371` (probably event 1741, inferred from its story id 1370), story event `1740`, multi-front `1730` (ended 2026-11-12) | 43, 3, 3 |

The expedition quests use a different `eventId` numbering than `eventList` (for example story event 1720 has prologue `1158` and expedition quests with `eventId` 1159). Which events the 46 ids belong to is not mapped yet.

- **Every quest's map is local:** all 3,974 `mapDataNo` values have a `battlemapdata_<no>` bundle, and all 3,607 map bundles are in the cache. Maps of the running events too (`1119001` to `1119003` for event 1740).
- The story of the running story event 1740 is local (`storyevent_1370_01` to `_10`, prologue `StoryEvent_Prologue_1370`), as are its web images (`image/event/story/1740/`).
- Only 3 battles of story event 1740 are cached: only the screens this account opened were cached.

### What is never local: the battle contents

The waves (enemy placement and timing), enemy stats, enemy skills and traps come only in the `battle/start` answer (`QuestBattleStartData.questData`: `waveData`, `npcStatusData`, `npcSkillData`, `placedGimmickData`). It is a `POST`, so Chromium never caches it, and none was captured. A quest can therefore be listed and shown on its map, but not fought, unless its `battle/start` answer is captured from the real server while the quest is still available (your OK, a proxy tool).

### Maps of old events (verified 2026-11-12)

- **The catalog keeps old maps.** All 3,607 `battlemapdata_*` bundles are in the catalog and in the cache. The maps of ended story event 1720 (`1106001` to `1106003`) are still there; the update of 2026-11-12 replaced 3 maps but removed none.
- 2,485 maps are used by a cached quest. The other 1,122 (219 of them in the `2000xxx` range, plus many `_m`/`_s` variants) are used by no cached quest: these are the candidates for battles of old events, raids and multi-front maps. Which map belonged to which old battle is not recorded anywhere local.
- A map bundle holds the terrain only: a grid of panels (`HighLand`, `NoEntry`, `NoPlacement`, `NoGround`, rotation), meshes and textures. Bases, waves and enemies come from the quest data.

### Could an old event be rebuilt? (assessment, unverified in game)

Yes in principle: the client plays whatever `battle/start` returns, and our server would write that answer. Per battle it needs a full `QuestData`:

| Part | Source |
|---|---|
| Map (`mapDataNo`), field, BGM | Local, but the right map number per old battle must be found (screenshots, videos) |
| Story scenes before and after | Local (story bundles of all 44 ended events) |
| Enemy units and base stats | Probably local: `npcList` has 10,292 NPCs with `hp`, `attack`, `defense`, `hitAccuracy`, `avoidRate`, KMF id, boss flag. Whether `battle/start` sends the same values is unverified |
| Waves (who spawns when and where) | **You** (`waveData`: time in ms plus 36 event types) |
| Bases, win and lose condition, cost limits | You, or copied from a similar cached quest |
| Enemy skills, AI priorities, attack ranges, affectors, traps | Not local. Must be taken from a captured `battle/start` of a similar quest, or written by hand |
| Event screens (story, raid, multi-front, strategic command, expedition) | Web app code local; event images partly local |
| Rewards, event shop, missions | Item list local; the event-specific lists must be written by hand |

The hard part is the enemy skills and AI, not the maps. One captured `battle/start` answer (your OK, a proxy) would show the exact format and the real values for one quest, and would make the rest much easier to fill in.

**Next step if wanted:** extract the quest definitions from the raw cache into a non-private table (game data only, no account fields), as `webcache_extract.py` does for the master lists.

## Still open (needs a live test, your OK)

1. Start the game against our server: hosts entry, local certificate, launcher arguments.
2. The real `POST` responses: only a traffic capture of the live server would show them.
3. Whether the web view (Chromium) trusts a local certificate.
