# Boot sequence and transport

- **The boot needs only static files**, all plain `GET` requests to one host. Every one of them can be served from data on this PC.
- **All bundles but one are already in the cache**, so the game asks the server for no bundle.
- **One catch:** bundle downloads use a native HTTP/2 client that ignores the Windows certificate store. It only matters for the one missing bundle.
- The web app drives Unity through **224 commands**. Only a few touch the network.

Read from the decompiled code and the files on this PC. The game was not started and no request was sent.

## Order of events

| # | Step | Request |
|---|---|---|
| 1 | Set up the environment (branch `release/latest`, host `app.lost-stories.net`) | none |
| 2 | Read the local file list from the 4,387 `raw_data/**/*.info` files | none |
| 3 | Title scene: compare the catalog hash, download the catalog only if it changed | `catalog.hash` |
| 4 | Check the two extra catalogs with `HEAD` | `Json_catalog.json`, `Binary_catalog.json` and their `.hash` |
| 5 | Download scene: catalog check again, then the remote file list | `filelist.json` |
| 6 | Download whatever is missing or changed | files and bundles |
| 7 | Open the web app | `web/index.html` and its scripts |
| 8 | The web app starts: title page, `user/create` | `/api/*` |

`branchList.txt` is never used.

## URLs

Base `URL` = `https://app.lost-stories.net/ab/release/latest/StandaloneWindows64`.

| Request | URL |
|---|---|
| Catalog hash | `URL/catalog.hash?time=<unix>` (body: the hash as text, saved one `6dd9f65d40bc0794edb7412df3dbb907`) |
| Catalogs | `URL/catalog.json?hash=<hash>`, `URL/Json_catalog.json`, `URL/Binary_catalog.json` |
| File list | `URL/filelist.json?time=<unix>`, JSON `{"Records":[{Type, Path, Hash, Size, Labels}]}` |
| Files and bundles | `URL/<path>?hash=<hash>` |
| Web app | `https://app.lost-stories.net/web/index.html?time=<unix>` |

Query strings are cache busters and can be ignored (*inferred*).

## How the game finds updates (2026-11-16)

There are three kinds of update, and none of them is a version check inside the game:

- **Content (bundles, media, master files):** at every start, steps 3 to 6 above. The game compares the server's `catalog.hash` with its own and downloads the catalog only if it changed, then compares the server's `filelist.json` with its local `.info` files and downloads what is missing or changed (verified in the code). The update of 2026-11-12 was of this kind ([Game data](../../docs/game/10-game-layout.md#game-updates)).
- **The web app (menus):** the server serves its files. `index.html` is loaded with a fresh `?time=` and `js/system/replacement.js` with a `?rev=`; that file lists a version stamp per web file (`fileTimeStamp`), which the app uses to load changed files past the web view's cache (verified). So a new web app needs no download step: the server just serves new files and stamps.
- **The program (Unity player, `ロススト.exe` and its data):** not updated by the game. On DMM, the DMM Game Player installs program updates (inferred: the game has no updater, and its "new version" page only links to `https://geass-game.com/` on DMM).

**The version check is the server's.** The web app asks Unity for the program version (`GET_APP_VERSION`, kept as `window.app_ver`) and sends it with every request as the header `X-App-Ver` (verified; all captured requests of 2026-11-14 to 16 sent `1.6.11`). The client compares nothing itself. It has a page `NewVersionRecommend` (`js/top/NewVersionRecommend.js`, saved in `local/work/web/fetched/web/`) that shows "現在のバージョン" (`app_ver`) and "最新のバージョン" (`requiredVersion` from its page answer) with a download button; but no client code leads there except a button in a debug menu of `MyPage`. How the real server sends an outdated client there is unknown (not captured; perhaps by refusing its requests). The only answer the client redirects on by itself is `resultCode: "maintenance"` (to the maintenance page); any other error shows the answer's `title` and `errorTxt` with a button to the top page.

**Last update (user's expectation, 2026-12-05, unverified):** the developer pushes a final update on 2026-12-06 that disables everything but story and archives, most likely as a program update through the DMM Game Player. The offline server cannot deliver it (it never forwards to the real one, 2026-12-05, checked in the server code). A player's own Player could patch the install, so the backup README tells players to start the game only through our launcher.

**For our server:** it ignores `X-App-Ver`, so it never asks for an update, and any program version the content fits keeps working. A game update on the real server does not reach a player of our server unless our server serves its new content.

## Serving the boot from this PC

| Need | Source |
|---|---|
| Hash files and catalogs | `LocalLow\dmm\ロススト\com.unity.addressables` (saved 2026-10-27). If the hashes match, nothing is downloaded |
| `filelist.json` | Rebuilt from the `.info` files: `local/work/server/offline/filelist.json` (`offline-server prepare filelist`, 4,387 records, 7.46 GB, all files present with the right size) |
| Bundles | Not needed: the game loads a bundle straight from the cache when the file exists and is large enough. 67,584 of 67,585 catalog bundles pass this check. The exception is `advfontmaterialdata.bundle` ([Game data](../../docs/game/10-game-layout.md)) |
| Web app | `local/work/web/webapp/app/web`, `local/work/web/fetched/web`, `local/work/web/cache-web/web` |

The served catalogs must match the saved ones exactly, or the cache names no longer match and the game tries to download everything.

## Native commands

The web app sends `zero://<COMMAND>?commandParam=<json>`, and Unity answers by running JavaScript in the page. 224 handlers exist. Groups: `Scene` 51 (open native screens, see [Story engine and scenes](../../docs/game/14-story-engine.md)), backgrounds 20, data 16, Live2D 16, KMF 16, display 15, sound 14, downloads 6, purchases 6, and smaller groups.

Commands that matter for the first start:

| Command | Offline |
|---|---|
| `GET_APP_VERSION`, `GET_DEVICE_INFO`, `GET_PLAYER_INFO`, `GET_SYSTEM_CONFIG` | Local |
| `GET_DMM_INFO` | Returns the launcher arguments ([Replacing the server](30-replacing-the-server.md)) |
| `GET_SNS_USER_ID`, `SAVE_SNS_USER_ID` | Local file, encrypted |
| `DOWNLOAD_ASSET_BY_CATEGORY` and the check commands | Compare against `filelist.json`. The title page checks `default` and `voice` |
| Purchase commands | Cannot work offline |

## Certificates

- **Catalog, hash files, file list, raw files** use `UnityWebRequest`, which trusts the Windows certificate store. A local CA should work.
- **The web view** is Chromium, which normally trusts the Windows store too. **Unverified until a live test.**
- **Bundle downloads** use `YetAnotherHttpHandler`, a Rust plugin with its own list of public root certificates. A local CA is **not** trusted there. It can fall back to HTTP/1.1. This only affects bundles missing from the cache.
- No certificate pinning in the managed code or the Addressables settings.
