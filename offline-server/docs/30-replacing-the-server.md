# Replacing the server: feasibility and API

Updated 2026-11-12. Audience: you and Claude. Related: [Boot sequence and transport](31-boot-sequence.md), [Account models](32-account-models.md), [Actions and state updates](33-actions.md), [Our server: design](40-our-server.md).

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
| `app.lost-stories.net` | `/web/*`, `/api/*`, `/ab/...` (catalog, file list, bundles) | **Redirect to our server**: hosts file or our BepInEx plugin, both with a local certificate (both work, [Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)) |
| `sdk-gameplayer.dmm.com` | Hourly login check | Not needed. Its callbacks are empty, so a failure changes nothing |
| `submit.backtrace.io`, AWS | Crash reports, push notifications | Not needed. Nothing at boot waits for them |

## Redirect without the hosts file (BepInEx)

Added 2026-11-13 from the code. **Works in the game** since 2026-11-14 ([BepInEx and our plugin](../../docs/tooling/53-our-bepinex-plugin.md)).

**A BepInEx plugin sends all game traffic to our server, so no hosts entry is needed.** We kept HTTPS, so the local certificate stays (it also names the server's IP address). The same plugin could also remove the launcher argument check ([below](#dmm-launcher)).

| Fact | Verified | Where |
|---|---|---|
| The game runs on Mono (`ロススト_Data/Managed`, no `GameAssembly.dll`), so Harmony patches work on the C# code | Yes | game folder |
| The host is defined in one place: `GetServerConnectionData` returns `Domain` and `CDNDomain` = `app.lost-stories.net`. `Scheme` is a fixed `"https://"` | Yes | `Zero.Config/Environment.cs` |
| Bundle and catalog URLs are built from `Environment.URL` (`Scheme + CDNDomain + "/ab/..."`). The three cached catalogs only contain the placeholder `{Zero.Config.Environment.URL}`, not the host | Yes | `Environment.cs`, `com.unity.addressables/*.json` |
| The web app is opened at `Environment.WebEntryURL` (`Scheme + Domain + "/web/index.html"`) | Yes | `Environment.cs` |
| The web app calls the API with relative paths (`/api/page/...`), so it follows the page's origin | Yes | `ajaxControl.js` |
| **One hardcoded host in the web app:** `window.chatURI = "wss://chat.lost-stories.net"` | Yes | `js/system/replacement.js` |

**How** ([how Harmony patches work](../../docs/tooling/53-our-bepinex-plugin.md)): our plugin patches `GetServerConnectionData` and replaces the host in its result; `Scheme` stays `https://`. The larger method avoids the risk that Mono's JIT inlines the tiny getters (`Domain`, `Scheme`). Verified 2026-11-14: the web view, the API calls and the catalogs all follow it. Our server serves the web app, so it can rewrite `chatURI` in `replacement.js` (to do later, see [Progress](../../docs/introduction/00-progress.md#later)).

**Plain HTTP** (not used, your decision 2026-11-13: only if HTTPS fails) would also need `Scheme` patched, and it is unknown whether the web view runs the web app normally from an `http://` origin and whether `UnityWebRequest` and the bundle downloader allow it.

**Hosts file versus plugin:**

| | Hosts file + local certificate | BepInEx plugin |
|---|---|---|
| Changes to the system | Hosts file, certificate store (admin rights) | None outside the game folder |
| Changes to the game folder | None | BepInEx files (`winhttp.dll`, `BepInEx/`, complete core libraries) |
| Risk of hitting the real server by mistake | Real server unreachable while the entry is set | Removing the plugin restores the real server |
| Bundle downloader certificate problem ([Boot sequence](31-boot-sequence.md#certificates)) | Remains | Remains (HTTPS kept) |
| Also needed for the translation plugin | No | Yes, same BepInEx install |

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
- **Actions** (`POST`) return the changed model rows, which the app merges ([Actions and state updates](33-actions.md)).
- **Errors:** `resultCode: "error"` with `title` and `errorTxt` shows a popup. `"maintenance"` opens the maintenance screen. HTTP 429 or 5xx shows a congestion popup.
- Logging endpoints (`/system/*`) need only an empty `200`.

## Endpoints and models (tables in `work/offline/`, private)

`cgls web endpoints` over all 180 web modules (2026-11-09):

- **211 endpoints**, 157 with a caller in the web code. Without one: 32 debug paths and 22 others. Largest groups: `guild` 23, `gameUser` 15, `challenge` 15, `knightmareFrame` 13, `card` 10, `arena` 10.
- **72 models:** 27 master lists (same for everyone) and 45 per-account models ([Account models](32-account-models.md)).
- **66 page modules.** 1,169 of their 1,180 model requests can be answered from local data. The 11 others belong to event and guild screens never opened.
- **Server time decides the content.** 40 web modules read the server's `currentTime`, which selects events, banners and schedules. Our server should report a **fixed date from the snapshot** so the cached data stays consistent.

## Events and quests

Moved to [Events, quests and battle data](../../docs/server/34-events-and-quests.md): what the server hands out for old and running events, the 4,902 local quest definitions, the maps of old events, and where battle data comes from.

## Still open (needs a capture, your OK)

- The real `POST` responses: only a traffic capture of the live server would show them. One battle (`battle/start`, `battle/end`) is captured so far ([Web files and request log](../../docs/server/36-web-files-and-requests.md#capturing-the-games-traffic-2026-11-14)).

Settled by the live test in the VM (2026-11-13/14, [Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)): the game starts against our server with a hosts entry or our BepInEx plugin, the web view and Unity's requests trust a local certificate, and dummy launcher arguments are accepted.
