# Boot sequence: what the game requests at start

Date: 2026-11-08. Audience: you and Claude. Related: [Offline server: feasibility](40-offline-server.md), [API analysis](41-api-analysis.md), [Asset bundles and catalog](11-bundles-and-catalog.md), [Findings from the game code](13-code-findings.md).

**Method:** read-only. Decompiled C# in `work/src`, the Addressables settings and catalogs the game already saved on this PC. **This analysis sent no request to any server and did not start the game.** Everything below is "verified in code" unless marked unverified. What the live server really answers was not checked.

## Result first

1. **The boot needs only static files and the web app, no API call.** Catalog hash, catalogs, the file list, bundles and the web app are plain `GET` requests to one host.
2. **Four of them can be served from data already on this PC:** the three catalogs and their hash files (`LocalLow\dmm\ロススト\com.unity.addressables`, saved 2026-10-27), the bundles in the game's cache, and `filelist.json`, which can be rebuilt from the 4,387 local `.info` files.
3. **`branchList.txt` is not used.** The method that builds its URL has no caller. The branch is the constant `release/latest`. Earlier notes that listed it as a boot file were wrong.
4. **No certificate pinning in Addressables.** `settings.json` has an empty `m_CertificateHandlerType`. This adds to the earlier search of `work/src` that found no managed pinning. Vuplex Chromium is still unchecked.
5. **No access tokens.** Both token strings in `Environment` are empty, so the `f4-access-token` header is never added to asset requests.

## Order of events

| # | Step | Where (verified) | Server request |
|---|---|---|---|
| 1 | `Environment.Initialize`: branch `release/latest`, one server entry `app.lost-stories.net` for API, web and CDN | `ApplicationEntryPoint.cs:134`, `Environment.cs` | none |
| 2 | Read the local file list: scan `raw_data/**/*.info` (4,387 files here) | `OnDemandFileManager.LoadLocalAsync` | none |
| 3 | Addressables starts from `StreamingAssets/aa/settings.json`. `m_DisableCatalogUpdateOnStart` is true, so nothing is checked yet | `ResourceManager.InitializeAsync` | none |
| 4 | Title scene: `UpdateCatalogAsync`. Addressables compares the remote hash with the saved hash and downloads the catalog only if they differ | `TitleScene.PreloadAsync`, `ResourceManager.cs:613` | `catalog.hash` |
| 5 | Two more catalogs: `HEAD` request for `Json_catalog.json` and `Binary_catalog.json`. Only a 2xx answer loads them (each has its own hash file) | `ResourceManager.cs:693`, `ExistsRemoteCatalog` | `HEAD` x2, then their hash files |
| 6 | Download scene: same catalog update, then the file list. Local list again, then the remote list | `DownloadSequence.UpdateCatalogAsync`, `LoadListAsync` | `filelist.json` |
| 7 | Sizes per label (category), a confirm window, then downloads of everything that is missing or has a different hash | `OnDemandFileManager.GetDownloadSizeAsync`, `Download` | files, see below |
| 8 | Web view opens the entry page. Unity gives the app version to the page by callback (`appVersionGet`) | `WebView.cs:63`, `VuplexWebView.cs:65`, `common/base.js` | `web/index.html`, then its scripts |
| 9 | Web app starts: `TopPage`, `POST /api/user/create` and so on | [API analysis](41-api-analysis.md) | `/api/*` |

## URLs the game builds

`URL` = `https://app.lost-stories.net/ab/release/latest/StandaloneWindows64` (platform is a constant).

| Request | URL | Notes |
|---|---|---|
| Catalog hash | `URL/catalog.hash?time=<unix>` (when `CDNQueryVersion` is above 0, also `&rand=<guid>`) | Body is the hash as text. The saved one is `6dd9f65d40bc0794edb7412df3dbb907` |
| Catalog | `URL/catalog.json?hash=<hash>` (only if the hash changed) | The saved copy is 71.9 MB. The built-in one in `StreamingAssets` is 113.7 MB |
| Extra catalogs | `URL/Json_catalog.json`, `URL/Binary_catalog.json`, plus `.hash` files | Saved copies: 16.3 MB and 22.0 MB |
| File list | `URL/filelist.json?time=<unix>` | JSON object `{"Records":[{Type, Path, Hash, Size, Labels}]}` (Unity `JsonUtility`, `Type` is a number 0 to 3). Format from `FileDataList`, `FileDataRecord` |
| Files with a hash | `URL/<Record.Path>?hash=<Hash>` (types `CachingDataFile`, `PersistentDataFile`) | Cached by hash |
| Files without a hash | `URL/<Record.Path>?time=<unix>` (type `NoCacheDataFile`) | Always fetched |
| Bundles | `URL/<bundle>?hash=<hash>` (set by `ConvertRequest`) | Names are in the catalog. When the bundle is already in the Unity cache, no request is expected (unverified) |
| Web entry | `https://app.lost-stories.net/web/index.html?time=<unix>` | The page loads its scripts with `?rev=<md5>` |

**Query strings are probably ignorable** for a stand-in server (cache busting), except `hash` for bundles, which is already part of the file name in the catalog (unverified).

## What a stand-in server needs for the boot

| Need | Source on this PC | Effort |
|---|---|---|
| `catalog.hash`, `Json_catalog.hash`, `Binary_catalog.hash` returning the saved hashes | `com.unity.addressables/*.hash` | Trivial. If the hashes match, nothing is downloaded |
| The catalog files, in case the game still asks | `com.unity.addressables/*.json` | Trivial, large files |
| `filelist.json` | **Rebuild** from the `.info` files (`type;hash;size;labels`, for example `2;C29FD16C…;355904;default`). Each local record becomes one list record | Small script. Result: the game sees nothing to download |
| Bundles and raw files | Unity cache and `raw_data`, used only if the game asks | Needs the cache folder layout, unverified |
| `web/*` | `work/webapp/app/web`, `work/fetched/web`, `work/cache-web/web` (images and other files from the web cache) | Done in the prototype |

Limits and open points:

- A rebuilt `filelist.json` only covers files that were downloaded to this PC. A category the account never downloaded has no records. The game may then try to load an asset it does not have (unverified).
- Nothing in the code shows what the real server does when the catalog changes. A game update after 2026-10-27 would break the match between the saved catalog and the live one, which does not matter offline.
- The game runs `UpdateCatalogAsync` at the title and again at the download scene, so both checks must succeed or the game goes to the error window (`GotoTopWithErrorWindowAsync`).
- If `filelist.json` fails to load, the download sequence logs "Fail to update on demand file list" and stops.

## Generator result (2026-11-08)

`scripts/filelist_from_info.py <raw_data> work/offline/filelist.json` read all `.info` files (read-only). Result, verified:

- **4,387 records, none unreadable, no duplicate paths, none without a hash.** The file is 616 KB.
- All records are type 2 (`PersistentDataFile`), so requests would use `?hash=`. Labels: `voice` 3,020, `default` 1,361, `prologue` 50, `prologue_voice` 44, `download` 4, and a few `BGM_*` and `default_low`. Total size **7.46 GB**.
- Every record points to a file that exists in `raw_data` with exactly the size in its `.info` file (0 missing, 0 size mismatches).
- Not verified: that the live list uses the same `Type` values and label names. `JsonUtility` field names (`Records`, `Type`, `Path`, `Hash`, `Size`, `Labels`) come from the class definitions, so the shape should match.

## Bundles offline (2026-11-08)

Method: read-only. Decompiled `Unity.ResourceManager.dll` (a copy under `work/src-other/Unity.ResourceManager/`, made with the installed `ilspycmd`) plus a check of every catalog entry against the cache folder. The game uses a **modified Addressables**: its own HTTP/2 downloader and its own cache layout.

How a bundle is loaded (verified in `AssetBundleResource.cs`, `AssetBundleRequestOptions.cs`, `CachingProxy.cs`):

1. The expected cache file is `Caching.defaultCache.path/<BundleName>_<Hash>`, with name and hash from the catalog entry. The cache folder is `LocalLow/Unity/dmm_ロススト` and the files sit directly in it.
2. The game first asks `asset-bundle/asset-bundle-hash.csv` (a bundle name to hash map in `LocalLow/dmm/ロススト`). A matching hash counts as cached. Otherwise it checks that the cache file exists.
3. Before any download it checks the file again: it must exist and be at least `BundleSize` bytes. If so, it loads the file directly with `AssetBundle.LoadFromFileAsync` and **sends no request**.
4. Only otherwise it downloads from `URL/<bundle id>` plus `?hash=<hash>` over HTTP/2 (`AssetBundleDownloadWorker`, the `YetAnotherHttpHandler` plugin) into that cache file.

Result against the three saved catalogs (verified):

| Catalog | Bundle entries | Valid cache file | Missing | Too small |
|---|---|---|---|---|
| `catalog.json` | 40,606 | 40,605 | 1 | 0 |
| `Json_catalog.json` | 11,404 | 11,404 | 0 | 0 |
| `Binary_catalog.json` | 15,575 | 15,575 | 0 | 0 |

- **An offline game does not need a bundle route** for 67,584 of 67,585 entries: every file exists and is large enough.
- **The one exception** is `data_assets_data/fontmaterial/advfontmaterialdata.bundle` (name hash `3457dcc55a81b7919b00f4853108ba4f`, content hash `8529c42dc6bad344f80d31c2ddf58349`). No version of it is in the cache, so the game would request it from the server when something loads it. The server cannot serve it from this PC. Whether the game ever loads it is unverified. A game that has been played through the story without it suggests it is rarely or never needed.
- The stand-in server's catalog routes must still match the saved catalogs exactly: if the catalog hash or a bundle hash differs, the cache names no longer match and the game would try to download.

## Next steps

1. Per-account model schemas for the fake account, see [API analysis](41-api-analysis.md).
2. Decide what the server answers for the one missing bundle (404 and see what happens when the game runs).
