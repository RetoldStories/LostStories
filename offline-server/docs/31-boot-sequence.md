# Boot sequence and transport

Updated 2026-11-10. Audience: you and Claude. Related: [Replacing the server](30-replacing-the-server.md), [Game data](../../docs/game/10-game-layout.md), [Story engine and scenes](../../docs/game/14-story-engine.md).

Read from the decompiled code and the files on this PC. The game was not started and no request was sent.

## In short

- **The boot needs only static files**, all plain `GET` requests to one host. Every one of them can be served from data on this PC.
- **All bundles but one are already in the cache**, so the game asks the server for no bundle.
- **One catch:** bundle downloads use a native HTTP/2 client that ignores the Windows certificate store. It only matters for the one missing bundle.
- The web app drives Unity through **224 commands**. Only a few touch the network.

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

## Serving the boot from this PC

| Need | Source |
|---|---|
| Hash files and catalogs | `LocalLow\dmm\ロススト\com.unity.addressables` (saved 2026-10-27). If the hashes match, nothing is downloaded |
| `filelist.json` | Rebuilt from the `.info` files: `work/offline/filelist.json` (`cgls game filelist`, 4,387 records, 7.46 GB, all files present with the right size) |
| Bundles | Not needed: the game loads a bundle straight from the cache when the file exists and is large enough. 67,584 of 67,585 catalog bundles pass this check. The exception is `advfontmaterialdata.bundle` ([Game data](../../docs/game/10-game-layout.md)) |
| Web app | `work/webapp/app/web`, `work/fetched/web`, `work/cache-web/web` |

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
