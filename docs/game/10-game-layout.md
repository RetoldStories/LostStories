# Game data: where it lives and what is missing

Updated 2026-11-12. Audience: you and Claude. Related: [Audio and video](11-audio-and-video.md), [Boot sequence](../../offline-server/docs/31-boot-sequence.md), [Backup and private data](../project/91-backup-and-privacy.md).

## In short

- The install folder `D:\Games\codegeass` (about 575 MB) holds only the Unity player and the code. The game downloads its content (about 27 GB) into `AppData\LocalLow` on first start.
- Unity 2021.3.45f2, **Mono** backend (DMM Games PC release). The game logic is ordinary .NET.
- **Asset bundles are not encrypted.** Audio and video are, and the key is known ([Audio and video](11-audio-and-video.md)).
- **Everything the game needs is on this PC**, except one font bundle (fetched separately) and data that only the server sends. Nothing was deleted.

## The three locations

| Location | Size | Content |
|---|---|---|
| `D:\Games\codegeass` | 575 MB | Player, base assets, `ロススト_Data\Managed\Assembly-CSharp.dll` (game code) |
| `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` | 7.1 GB | CRIWARE media in `raw_data` (sound 6 GB, video 1.1 GB), the Addressables catalogs, the web view's cache (`Vuplex.WebView`, **private**), logs |
| `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` | 19.8 GB | Unity's bundle cache, 68,600 files named `<name hash>_<content hash>` |

- Every media file in `raw_data` has a `<name>.info` file beside it (`type;hash;size;labels`). The game rebuilds its local file list from them ([Boot sequence](../../offline-server/docs/31-boot-sequence.md)).
- Sound by folder: story voices (`Voice\Adv\Main`, 3 GB), character voices (`Voice\Chara\<id>`, 1.5 GB), BGM (0.2 GB), sound effects (0.1 GB).
- To move the data to another drive: close the game, move the folder, and create a junction at the old path (`mklink /J "<old path>" "<new path>"`).

## Bundles and catalogs

- Format `UnityFS` v7, built with Unity 2019.4.31f1 (the player is newer, which is normal). UnityPy reads them with no key.
- Three catalogs map asset names to bundles: `catalog.json` (40,606 bundles: Live2D, sprites, backgrounds, KMF, effects, data), `Json_catalog.json` (11,404 bundles: story and voice JSON) and `Binary_catalog.json` (15,575 bundles: images stored as raw bytes).
- Bundle names in the catalog start with `{Zero.Config.Environment.URL}`, which the game expands to `https://app.lost-stories.net/ab/release/latest/StandaloneWindows64`.
- `cgls game catalog-index` maps every catalog bundle to its cache file: `work/index/bundles.tsv`.

## Game updates

### 2026-11-12: content update only (verified against the backup)

Compared every file in the three locations with the 2026-11-06 backup (size, then CRC32) using `cgls backup compare`. Full list: `work/update-2026-11-12/diff-vs-backup.tsv`.

- **The program did not change.** `D:\Games\codegeass` is byte-identical apart from `debug.log`, so `Assembly-CSharp.dll` and the decompiled code in `work/src` are still current.
- **11 bundles were replaced** by new versions under the same names (about 0.5 MB in total). The old versions are still in the cache.

  | Bundles | What they are |
  |---|---|
  | `pilot_405001_*` (7) | Images of pilot 405001: situation images, battle portraits, cut-in |
  | `battlemapdata_1102001` to `_1102003` (3) | Battle map data |
  | `arenaenemyuniticon` (1) | Battle UI widget for arena enemy icons |

- **1 new movie:** `raw_data\Movie\Adv\MemorialMovie_391051.usm` (11 MB), the first file named `MemorialMovie`. Not decoded yet.
- The three catalogs changed content but kept the same bundle counts. `asset-bundle-hash.csv` gained the 11 new hashes.
- The other differences are not part of the update: the web view's cache (private), logs, Unity analytics files, and the 3 BGM banks downloaded on 2026-11-08. Rechecked with the game closed: same result.
- **Web app (checked with the game closed):** no JS, template or CSS file changed. 43 images were in no earlier copy: 28 affiliation icons, main story chapter panels and buttons `0652` to `0655`, entangle chapter `205`, gacha `1804` banner and title, event mission tab `1528`, a ticket item. `announcement_digest.json` has one new announcement (id 2769). Whether these images are new on the server or just newly cached is not known. Merged into `work/cache-web` (source label `live-2026-11-12`); raw copy in `work/webcache-raw/live-2026-11-12` (**private**).
- Story JSON did not change (`Json_catalog.json` has the same bundles), so the new chapter panels do not come with new story text in the cache.
- Backed up by the supplement archive `backup/codegeass-update-2026-11-12.7z` ([Backup](../project/91-backup-and-privacy.md)).
- `work/index/bundles.tsv` was rebuilt from the new catalogs. `advfontmaterialdata.bundle` is still the only catalog bundle not in the cache.

## Stale cache files (report only, nothing deleted)

Checked 2026-11-06 against all three catalogs:

| Group | Files | Size |
|---|---|---|
| Listed in a catalog (current) | 67,584 | 19.25 GB |
| Not in any catalog, probably stale | 1,016 | 0.52 GB |
| of these, an older version of a current bundle | 888 | 0.44 GB |

The game has its own cleanup code (`ClearAllAssetBundlesOldCacheAsync`). When it runs was not checked.

## What is missing (audit 2026-11-09, updated 2026-11-10)

Before the 2026-11-12 update, the game folder, the bundle cache and `raw_data` matched the backup. All 4,387 files in the rebuilt file list exist with the right size.

| Missing | Count | Matters for | State |
|---|---|---|---|
| `advfontmaterialdata.bundle` (story speaker text font material) | 1 | The only catalog bundle not in the cache | Fetched 2026-11-09 to `work/fetched/bundle-test/`. Built with an older Unity, and its MD5 does not match the catalog hash, so whether the game accepts it is untested |
| Master lists for event and guild screens never opened (`guildRequestItemList`, five raid and multi-front lists) and `cardExpList` | 7 | Those screens on our server | Only the server sends them. Needs a capture or a live test |
| Announcement images | 0 | Old announcement popups | All fetched (2026-11-10 and 2026-11-12) |
| Page responses of screens never opened (events, guild search, tutorial) | about 20 | Real response shapes for our server | Only by playing those screens or a capture (private) |

**Not missing:** 38 `.png` references sit in unused stylesheets, 21 images do not exist on the server (HTTP 403), and the 79 debug and test web files are out of scope by your decision (2026-11-09).

**Cannot be checked offline:** images whose names are built at runtime, story text the server might send, and `POST` responses (never cached).
