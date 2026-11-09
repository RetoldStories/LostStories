# Offline server: feasibility

Date: 2026-11-08. Audience: you and Claude. Related: [Progress](00-progress.md), [Code findings](13-code-findings.md), [Menus and master data](22-menus-and-master-data.md), [Backup and private data](91-backup-and-privacy.md).

**Question:** can a custom server replace `app.lost-stories.net` (redirected through the hosts file) so the game runs offline?

**Method:** read-only. Decompiled code in `work/src`, the web app in `work/webapp/app`. **This analysis sent no request to any server and changed nothing on the system** (no hosts file, no certificate). The static files fetched later are logged in [Web files and fetch log](46-web-files-and-fetch-log.md).

## Result first

**Feasible in principle, and the client side is friendly. The cost is the server logic, not the redirect.** Three findings make it easier than usual, and three make it hard.

| Easier | Why (verified unless marked) |
|---|---|
| One host | `Zero.Config/Environment.cs` has a single server entry, `app.lost-stories.net`, for API, web app and CDN. No other `ServerConnectionType` exists |
| No certificate pinning in managed code | A search of `work/src` found no `CertificateHandler`, `ServerCertificateValidation` or pinning. The scheme is hard-coded `https://`. Chromium inside Vuplex and the native plugins were **not** checked (unverified) |
| Content is already local | Story JSON, bundles, voices and video are in the cache (see [Game layout](10-game-layout.md)). The web app is complete locally (180 JS, 138 templates, 69 CSS): extracted from the cache to `work/webapp/app/web` and, for the screens that were never opened, fetched from the server into `work/fetched/web` (see [Web files and fetch log](46-web-files-and-fetch-log.md)) |

| Harder | Why |
|---|---|
| The server holds all game logic and state | Pages, decks, gacha, quests, stamina, rewards, guilds. 213 path constants in `web/js/system/apiPathMapping.js`, 175 without the `debug` group |
| Response formats are mostly unknown | Only `GET /api/page/*` responses were ever cached (24 page types on 2026-11-06, 47 on 2026-11-09 after you opened more screens). `POST` responses (battle, gacha, deck save, ...) were never cached. Request and response bodies must be rebuilt from the JS and C# code that reads them |
| Master data is a snapshot | 47 lists (31 on 2026-11-06) from one account's sessions. Lists for event screens never opened are missing (7, see [Missing files audit](14-missing-files-audit.md)), new events add more, and account lists were deliberately dropped |

## What the game contacts

| Host | Used for | Replaceable by hosts file? |
|---|---|---|
| `app.lost-stories.net` | `/web/*` app, `/api/*`, `/ab/release/latest/StandaloneWindows64/` (catalog, bundles, `filelist.json`). `branchList.txt` is unused, see [Boot sequence](42-boot-sequence.md) | **Yes**, this is the target |
| `sdk-gameplayer.dmm.com` | DMM login check (`DmmClientHelper`, repeated timer) | Possible, but needs its own fake and certificate. Without the launcher arguments the game quits at startup (see the login section) |
| `submit.backtrace.io` | Crash reports | Not needed. Block or ignore |
| AWS SNS (`AWSSDK`) | Push notification helper | Not needed (unverified) |

## API conventions (verified from `ajaxControl.js` and `apiPathMapping.js`)

- Request headers: `F4-Access-Token`, `X-User-Identity`, `X-App-Ver`, `X-PlatForm`, `X-Client-Model-Name`, `X-Client-OS-Ver`, `X-Web-Session-Id`, `X-Request-Id`, and in the Unity web view `X-Viewer-Identity`, `X-Onetime-Token`. Timeout 20 s. The token strings in `Environment` are empty.
- Response fields the client acts on: `resultCode` (`error`, `maintenance`), `resourceUpdated`, `forceClearCache`, `interrupt.page`, `title` and `errorTxt` for popups, `advertisementList`. HTTP 429/502/503/504 show a congestion popup.
- Path groups (count of constants): `guild` 23, `gameUser` 15, `challenge` 15, `knightmareFrame` 13, `card` 10, `arena` 10, `user` 8, `training` 8, `money` 8, `battle` 8, `system` 5, `page` 5, `gacha` 5, `auth` 4, `expedition` 4, `multifront` 4, and about 20 smaller groups. Logging endpoints under `/system/` only need an empty `200`.
- Unity gets battle setup from the web app as a JSON string (`Zero.Web.Command.Scene.PushBattleBase`). Battles run in the client (`Zero.Battle`, 1,284 types), so a server can probably accept results without simulating them. Whether the real server validates results is unknown, and it does not matter offline.

## Login and the DMM launcher (verified in the code 2026-11-08)

Correction: an earlier version of this page said the game carries on without the launcher arguments. **That was wrong.** See the next section.

- `DmmClientHelper.Initialize` reads `/access_token=`, `/viewer_id=` and `/onetime_token=` from the command line. `IsValidCommandArgs` only checks that all three keys exist.
- `ApplicationEntryPoint.InitializeAboutDmmAsync` (line 553) shows the dialog "DMM GAMES PLAYERから起動して下さい。" and quits when the SDK is not initialized. The startup then waits forever.
- The web app asks Unity for `viewer_id` and `onetime_token` (`GetDmmInfo`) and sends them to `/auth/login`. A fake server can accept any values. `GetDmmInfo` calls `int.Parse` on the viewer id, so it must be numeric.
- Never start the game through the DMM launcher while the hosts file points at a fake server with a real account. Auth detail: [API analysis](41-api-analysis.md) (identity travels in request headers, `/auth/login` is only for Apple/Google linking).

## Patching out the DMM login

**Verdict: feasible, and very easy. The check can even be satisfied with no patch at all.**

What the DMM code does (all verified in `work/src`):

| Part | Effect | Needed offline? |
|---|---|---|
| `InitializeAboutDmmAsync` | Gate at startup: no valid arguments gives the dialog and quit | The only real blocker |
| `NetGameApiSdk.Initialize` | Stores the three values and sets a flag. **No network call, no validation** | No |
| `RepeatLoginCheckAsync` | Calls `CheckLogin` against `sdk-gameplayer.dmm.com` every hour. **Both callbacks are empty**, so failure is ignored | No. A failed call changes nothing |
| `GetViewerIdHash` | Suffix for local prefs key names. Returns `""` when uninitialized | Harmless either way |
| `GetDmmInfo` | Hands viewer id and one-time token to the web app | Server side only |
| Payments (`Payment`, `GetPoint`, ...) | Not called outside the SDK folder | No |

| Option | What | Effort | Notes |
|---|---|---|---|
| **A. Fake arguments, no patch** | Start `ロススト.exe` directly with `/access_token=x /viewer_id=1 /onetime_token=y` | Minutes | Changes no file. The hourly check would send the fake token to DMM unless the DMM host is blocked or redirected to the local server. Starting the game needs your permission |
| **B. BepInEx plugin** (Harmony) | Patch `InitializeAboutDmmAsync` to skip the dialog, or `DmmClientHelper.Initialize` to call `NetGameApiSdk.Initialize` with fixed values, and turn `StartRepeatLoginCheckTimer` into a no-op | Hours (a few lines of C# plus a BepInEx install) | Survives game updates better than a patched DLL. Needs the BepInEx install OK |
| **C. Edit `Assembly-CSharp.dll`** | dnSpyEx or ILSpy-based edit of the same method | Hours | The edited DLL is overwritten by updates, and the file in the game folder must change (needs your OK). Keep the original |
| D. Remove all DMM code | Delete the SDK folder and all callers | Not needed | Only two callers outside the SDK (`ApplicationEntryPoint`, `UserInfo`) |

Recommendation: **A first** (nothing to patch), **B** if you want a permanent, launcher-free start. Both still need the hosts redirect and certificate for `app.lost-stories.net`.

Open points (unverified): whether the executable is started with other expectations from the launcher (working directory, environment), and what the game does with `/viewer_id=1` on first login against a fake `/auth/login`. The one-time token expiry (`OneTimeTokenExpired = 101`) is a DMM-side error code and never reaches our server.

## What a server would need

| Part | Work | Difficulty |
|---|---|---|
| HTTPS on `127.0.0.1:443` with a certificate for `app.lost-stories.net` | A local CA trusted by Windows (system change, needs your OK) | Low, but risky if the CA key leaks. Keep it in `work/` and delete it after |
| Static files: `/web/*`, `catalog.hash/json`, `filelist.json` (rebuilt from local `.info` files), bundles | Serve from `work/webapp/app/web` and the LocalLow copies. Bundle and cache names are in `work/index/bundles.tsv` | Low to medium |
| `GET /api/page/*` | Replay the 24 cached pages, then synthesize the rest from JS templates | Medium |
| `POST` actions and state | Fake account, deck, items, gacha, quests, rewards, saved in a local file | High, and the bulk of the work |
| Missing master data | Unknown for uncached screens. Some may be rebuilt from bundle data (`OnDemand/Data`, 4,769 entries) | Unknown |

## Suggested stages (each needs your OK where it changes the system)

1. **Offline preparation (done 2026-11-08, see [API analysis](41-api-analysis.md)):** write `scripts/` to dump every endpoint's expected request and the JS code that reads its response into a table. Rebuild a schema per page from the cached responses.
2. **Local server prototype** (Python standard library, `http.server` with `ssl`) on a high port, tested with a browser against `work/webapp/app/web` only. No game involved.
3. **Hosts and certificate on this PC** (reversible: one hosts line, one CA certificate). Start the game and see how far the boot gets. Collect which paths it requests.
4. Fill endpoints in the order the game asks for them: auth, `TopPage`, `MyPage`, tutorial, quests.

## Risks and open points

- **Account and terms:** a client talking only to a local server never contacts DMM or the game server, so the account is not involved. Starting the game normally later is unchanged. Terms and copyright of re-implementing a game server for private use are your call, not checked here.
- **Update trap:** a game update changes API shapes, and the cached snapshot goes stale.
- **Traffic capture would help a lot** (real request and response bodies from your own client, for example with mitmproxy), but it contacts the live server with your account. Not done, needs your explicit OK and a tool install OK.
- **Unverified:** Vuplex Chromium certificate handling, whether the web app needs more files than the 212 cached, and whether anything in the game validates the server's response beyond what is listed.
