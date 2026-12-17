# Replacing the server: feasibility and API

Can a local server replace `app.lost-stories.net`, so that the game runs offline? This page answers that from the code only; no request was sent for this analysis.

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
| `app.lost-stories.net` | `/web/*`, `/api/*`, `/ab/...` (catalog, file list, bundles) | **Redirect to our server** with our BepInEx plugin and a local certificate (works, [Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)) |
| the SDK host | Hourly login check | Not needed. Its callbacks are empty, so a failure changes nothing |
| `submit.backtrace.io`, AWS | Crash reports, push notifications | Not needed. Nothing at boot waits for them |

## Redirect with BepInEx

Chosen 2026-11-22 (your decision). Found 2026-11-13 from the code, **works in the game** since 2026-11-14 ([BepInEx and our plugins](../../docs/tooling/53-bepinex.md)).

**Fallback for testers: a hosts entry** (your decision, 2026-12-13). The plugin stays the route we develop for, but the README describes a hosts-file line `127.0.0.1  app.lost-stories.net` (README step 7b), in case the plugin cannot be installed or breaks during development. It worked with the unmodified game in the test VM on 2026-11-13, with the same local certificate. The VM scripts keep no hosts option: the servers are down, so there is no need to test in a separate copy of the game (your decision, 2026-12-13).

| | Hosts entry + local certificate | BepInEx plugin |
|---|---|---|
| Changes to the system | Hosts file, certificate store (admin rights) | Certificate store only |
| Changes to the game folder | None | BepInEx files (`winhttp.dll`, `BepInEx/`, complete core libraries) |
| Bundle downloader certificate problem ([Boot sequence](31-boot-sequence.md#certificates)) | Remains | Remains (HTTPS kept) |
| Log forwarding, translation plugin | Not available | Available, same BepInEx install |

**A BepInEx plugin sends all game traffic to our server.** No hosts entry and no system change are needed. We kept HTTPS, so the local certificate stays (it also names the server's IP address).

All verified, in the code or the game folder:

- The game runs on Mono (`ロススト_Data/Managed`, no `GameAssembly.dll`), so Harmony patches work on the C# code (game folder).
- The host is defined in one place: `GetServerConnectionData` returns `Domain` and `CDNDomain` = `app.lost-stories.net`. `Scheme` is a fixed `"https://"` (`Zero.Config/Environment.cs`).
- Bundle and catalog URLs are built from `Environment.URL` (`Scheme + CDNDomain + "/ab/..."`). The three cached catalogs only contain the placeholder `{Zero.Config.Environment.URL}`, not the host (`Environment.cs`, `com.unity.addressables/*.json`).
- The web app is opened at `Environment.WebEntryURL` (`Scheme + Domain + "/web/index.html"`) (`Environment.cs`).
- The web app calls the API with relative paths (`/api/page/...`), so it follows the page's origin (`ajaxControl.js`).
- **One hardcoded host in the web app:** `window.chatURI = "wss://chat.lost-stories.net"` (`js/system/replacement.js`).

**How** ([BepInEx and our plugins](../../docs/tooling/53-bepinex.md)): our plugin patches `GetServerConnectionData` and replaces the host in its result; `Scheme` stays `https://`. The larger method avoids the risk that Mono's JIT inlines the tiny getters (`Domain`, `Scheme`). Verified 2026-11-14: the web view, the API calls and the catalogs all follow it. Our server serves the web app, so it can rewrite `chatURI` in `replacement.js` (to do later, see [Progress](../../docs/introduction/00-progress.md#later)).

**Plain HTTP** (not used, your decision 2026-11-13: only if HTTPS fails) would also need `Scheme` patched, and it is unknown whether the web view runs the web app normally from an `http://` origin and whether `UnityWebRequest` and the bundle downloader allow it.

### The local CA on other people's PCs (open, I-032)

Noted 2026-11-18, **must be solved before the first public release.** The redirect needs our own CA (`offline-server certs`, `data/server/certs/cgls-ca.crt`) in the Windows certificate store of the PC that runs the game. In our test VM that is harmless. On a player's own PC it is a risk: a CA in the store is trusted for every website, so whoever holds its key (`cgls-ca.key`) could make a certificate for any site, for example a bank, and that PC would accept it. Today the key lies unprotected on the PC that makes the certificates, and it is valid for 10 years.

Ways to limit it (not built, not tested):

- **Name constraints:** make the CA valid only for our names (`app.lost-stories.net` and the server's address), so it cannot vouch for anything else. Open: whether Windows' certificate checks, Chromium in the web view and Unity's `UnityWebRequest` all honour name constraints.
- **One CA per installation, its key deleted after signing:** each player makes their own CA, which signs the server certificate once and is then thrown away. Open: a new server certificate (needed at least every 398 days) then needs a new CA and a new import.
- **No CA in the store at all:** let our BepInEx plugin accept exactly our server certificate (pinning it in the game process) instead of trusting a CA system-wide. This fits the chosen redirect best, since the plugin is in the game anyway. Open: whether the web view (Chromium) and Unity's downloaders can be hooked for that.
- **Removal:** a guide and a command to remove the CA again, as the capture guide does for mitmproxy's certificate.

## Start arguments

- The game needs three start arguments: `/access_token=`, `/viewer_id=`, `/onetime_token=`.
- **Simplest offline start (no patch):** run `ロススト.exe /access_token=x /viewer_id=1 /onetime_token=y`.
- **Never** start the game with the real account while the plugin is installed in the game folder it uses: the plugin would send the real account's traffic to our server.

## How the web app talks to the server

Verified in `ajaxControl.js`, `apiPathMapping.js`, `TopPage.js`:

- **Identity travels in headers** on every request: `X-Viewer-Identity` and `X-Onetime-Token` (from the start arguments), `X-User-Identity` (the game's own `snsUserId`), plus app version and device headers. There is no login call. `/auth/login` is only for linking Apple or Google accounts.
- **First start:** with no user, the title page plays the prologue and posts `user/create`. The server returns `user.snsUserId`, which Unity stores encrypted and the app sends from then on.
- **Pages:** `GET /api/page/<Page>?value=<model ids>`. The response is a JSON object keyed by model id, plus `currentTime` and `resultCode`. The app stores the models and reuses them.
- **Actions** (`POST`) return the changed model rows, which the app merges ([Actions and state updates](33-actions.md)).
- **Errors:** `resultCode: "error"` with `title` and `errorTxt` shows a popup. `"maintenance"` opens the maintenance screen. HTTP 429 or 5xx shows a congestion popup.
- Logging endpoints (`/system/*`) need only an empty `200`.

## Endpoints and models (tables in `data/research/tables/`, private)

`cgls server endpoints` over all 180 web modules (2026-11-09):

- **211 endpoints**, 157 with a caller in the web code. Without one: 32 debug paths and 22 others. Largest groups: `guild` 23, `gameUser` 15, `challenge` 15, `knightmareFrame` 13, `card` 10, `arena` 10.
- **72 models:** 27 master lists (same for everyone) and 45 per-account models ([Account models](32-account-models.md)).
- **66 page modules.** 1,169 of their 1,180 model requests can be answered from local data. The 11 others belong to event and guild screens never opened.
- **Server time decides the content.** 40 web modules read the server's `currentTime`, which selects events, banners and schedules. Our server should report a **fixed date from the snapshot** so the cached data stays consistent.

## Events and quests

Moved to [Events, quests and battle data](../../docs/server/34-events-and-quests.md): what the server hands out for old and running events, the 4,902 local quest definitions, the maps of old events, and where battle data comes from.

## Still open (needs a capture, your OK)

- The real `POST` responses: only a traffic capture of the live server would show them. Captured so far (2026-11-16): six battles (`battle/start`, `battle/end`), a `battle/skip`, eleven story episodes and the screens of training, gacha and decks ([The web app](../../docs/server/36-web-app.md#captures-of-the-games-traffic)); missing above all the tutorial and the other menu screens' actions.

Settled by the live test in the VM (2026-11-13/14, [Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md)): the game starts against our server through our BepInEx plugin, the web view and Unity's requests trust a local certificate, and dummy start arguments are accepted.
