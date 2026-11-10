# Game data: where it lives and what is missing

Updated 2026-11-10. Audience: you and Claude. Related: [Audio and video](12-audio-and-video.md), [Boot sequence](42-boot-sequence.md), [Backup and private data](91-backup-and-privacy.md).

## In short

- The install folder `D:\Games\codegeass` (about 575 MB) holds only the Unity player and the code. The game downloads its content (about 27 GB) into `AppData\LocalLow` on first start.
- Unity 2021.3.45f2, **Mono** backend (DMM Games PC release). The game logic is ordinary .NET.
- **Asset bundles are not encrypted.** Audio and video are, and the key is known ([Audio and video](12-audio-and-video.md)).
- **Everything the game needs is on this PC**, except one font bundle (fetched separately) and data that only the server sends. Nothing was deleted.

## The three locations

| Location | Size | Content |
|---|---|---|
| `D:\Games\codegeass` | 575 MB | Player, base assets, `ロススト_Data\Managed\Assembly-CSharp.dll` (game code) |
| `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` | 7.1 GB | CRIWARE media in `raw_data` (sound 6 GB, video 1.1 GB), the Addressables catalogs, the web view's cache (`Vuplex.WebView`, **private**), logs |
| `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` | 19.8 GB | Unity's bundle cache, 68,600 files named `<name hash>_<content hash>` |

- Every media file in `raw_data` has a `<name>.info` file beside it (`type;hash;size;labels`). The game rebuilds its local file list from them ([Boot sequence](42-boot-sequence.md)).
- Sound by folder: story voices (`Voice\Adv\Main`, 3 GB), character voices (`Voice\Chara\<id>`, 1.5 GB), BGM (0.2 GB), sound effects (0.1 GB).
- To move the data to another drive: close the game, move the folder, and create a junction at the old path (`mklink /J "<old path>" "<new path>"`).

## Bundles and catalogs

- Format `UnityFS` v7, built with Unity 2019.4.31f1 (the player is newer, which is normal). UnityPy reads them with no key.
- Three catalogs map asset names to bundles: `catalog.json` (40,606 bundles: Live2D, sprites, backgrounds, KMF, effects, data), `Json_catalog.json` (11,404 bundles: story and voice JSON) and `Binary_catalog.json` (15,575 bundles: images stored as raw bytes).
- Bundle names in the catalog start with `{Zero.Config.Environment.URL}`, which the game expands to `https://app.lost-stories.net/ab/release/latest/StandaloneWindows64`.
- `scripts/catalog_index.py` maps every catalog bundle to its cache file: `work/index/bundles.tsv`.

## Stale cache files (report only, nothing deleted)

Checked 2026-11-06 against all three catalogs:

| Group | Files | Size |
|---|---|---|
| Listed in a catalog (current) | 67,584 | 19.25 GB |
| Not in any catalog, probably stale | 1,016 | 0.52 GB |
| of these, an older version of a current bundle | 888 | 0.44 GB |

The game has its own cleanup code (`ClearAllAssetBundlesOldCacheAsync`). When it runs was not checked.

## What is missing (audit 2026-11-09, updated 2026-11-10)

The game folder, the bundle cache and `raw_data` match the backup. All 4,387 files in the rebuilt file list exist with the right size.

| Missing | Count | Matters for | State |
|---|---|---|---|
| `advfontmaterialdata.bundle` (story speaker text font material) | 1 | The only catalog bundle not in the cache | Fetched 2026-11-09 to `work/fetched/bundle-test/`. Built with an older Unity, and its MD5 does not match the catalog hash, so whether the game accepts it is untested |
| Master lists for event and guild screens never opened (`guildRequestItemList`, five raid and multi-front lists) and `cardExpList` | 7 | Those screens on our server | Only the server sends them. Needs a capture or a live test |
| Announcement images | 196 | Old announcement popups | 5 of 201 fetched 2026-11-10. The rest needs your OK |
| Page responses of screens never opened (events, guild search, tutorial) | about 20 | Real response shapes for our server | Only by playing those screens or a capture (private) |

**Not missing:** 38 `.png` references sit in unused stylesheets, 21 images do not exist on the server (HTTP 403), and the 79 debug and test web files are out of scope by your decision (2026-11-09).

**Cannot be checked offline:** images whose names are built at runtime, story text the server might send, and `POST` responses (never cached).
