# Game layout and data locations

Date: 2026-11-04, updated 2026-11-08. Audience: you. Related: [Progress](00-progress.md), [Bundles and catalog](11-bundles-and-catalog.md), [Audio and video](12-audio-and-video.md), [Backup and privacy](91-backup-and-privacy.md).

## Where is the rest of the game?

The download was larger than 6 GB, but `D:\Games\codegeass` is only about 575 MB. It holds the launcher and the Unity player. On first start the game downloads its real content and stores it under `AppData\LocalLow`. Details in the sections below.

## Summary

- The game is a Unity 2021.3.45f2 **Mono** build (DMM Games PC release). Game logic is plain .NET.
- Content is delivered through **Unity Addressables** plus a separate **CRIWare** media pipeline.
- **Asset bundles are not encrypted** (plain `UnityFS` v7; 60 of 60 random bundles loaded in UnityPy).
- **Voice audio is encrypted** (HCA cipher type 56, key found, see [Audio and video](12-audio-and-video.md)). Encryption is not limited to voices: all 9 BGM and sound effect samples tested on 2026-11-06 use type 56 too. An older sample, `bgm_001`, read as not encrypted.
- Videos are standard CRIWare `.usm` (Sofdec) with a masked video stream. The same key decodes them, see [Audio and video](12-audio-and-video.md).
- **Story text is in plain JSON bundles** listed in `Json_catalog.json`, not `catalog.json` (extracted and verified 2026-11-06). **Master data comes from the server** through the web app's API. See [Translation plan](20-translation-plan.md).

## The three data locations

| Location | Size | Files | Role |
|---|---|---|---|
| `D:\Games\codegeass` | ~575 MB | few | Player, base assets, managed code |
| `LocalLow\dmm\ロススト` | 7.12 GB | 9,144 | CRIWare media (`raw_data`, 6.94 GB), Addressables catalogs, manifest, logs |
| `LocalLow\Unity\dmm_ロススト` | 19.77 GB | 68,610 | Unity's Addressables bundle cache |

### `LocalLow\dmm\ロススト`

| Folder | Size | Content |
|---|---|---|
| `raw_data\Sound` | ~6.0 GB | `.acb` (2,439) and `.awb` (1,636) CRIWare audio |
| `raw_data\Movie` | ~1.1 GB | `.usm` videos (307 files): Adv 562 entries (464 MB), Ending, GachaTop, Battle, KmfStory, LowLevel |
| `com.unity.addressables` | 0.1 GB | `catalog.json` (72 MB), `Json_catalog.json` (16 MB), `Binary_catalog.json` (22 MB), `*.hash` files |
| `asset-bundle\asset-bundle-hash.csv` | 4.6 MB | 68,859 rows of `hash1,hash2` |
| `Vuplex.WebView` | 79 MB (2026-11-06) | Chromium data for the in-game web app: cached pages and API responses, plus cookies and local storage. **May hold account data, do not share** |
| `backtrace`, `Unity` | small | Crash reports, analytics |
| `Player.log`, `Player-prev.log` | small | Unity logs (GPU: RTX 3080, Vuplex 3D WebView 3.14.1, Sign in with Apple plugin 1.4.3) |

Each downloaded media file has a sibling `<name>.info` file (4,382 of them). Example content: `2;8DE45251DF74...F081;60372256;default`. The fields look like format version, a SHA-1 style hash, size in bytes and a profile name. This is an interpretation, not confirmed.

#### Audio breakdown (`raw_data\Sound`)

| Folder | Files | Size |
|---|---|---|
| `Voice\Adv\Main` | 3,548 | ~3.0 GB (story voice, the biggest block) |
| `Voice\Chara\<id>` | ~100 character folders | ~1.5 GB (ids 101–902, `502_male`, `512_female`, etc.) |
| `Bgm\{Adv,Battle,Common,Title}` | 296 | ~0.2 GB |
| `Se\{Adv,Chara,KnightmareFrames,KnightmareStories}` | ~1,400 | ~0.1 GB |
| `Voice\{Prologue,Tutorial,Adv\*}` | ~170 | small |

### `LocalLow\Unity\dmm_ロススト`

- **66,000+ bundle files** sit directly in the folder, named `<hash1>_<hash2>` (both 32 hex characters).
- There are also **237 empty directories** named with just the first hash. They contain no files.
- 232 of those directories have 0 subfolders and 5 have 1. Unity creates them for versioned cache entries.
- Of the 68,859 CSV rows, **67,711 match a cache file name** exactly. `hash1` = bundle name hash, `hash2` = content hash. So the cache is nearly complete and the CSV is the local version manifest.
- Sizes: 64,947 files under 1 MB, 3,640 between 1 and 10 MB, 22 between 10 and 50 MB, 1 over 50 MB (50.8 MB, `e54d6bd4...`).
- Write dates: 986 files from 2026-04, 1,838 from 2026-05, **65,780 from 2026-10**. The bulk was downloaded in a single October run, and the older ones are leftovers from earlier versions.
- The 19.8 GB is not a duplicate pile. It is the full content set, with few older versions mixed in.

**Stale file report (2026-11-06, report only, nothing deleted).** Compared with the bundle names and hashes in all three catalogs, using `scripts/catalog_index.py`:

| Group | Files | Size |
|---|---|---|
| Cache files directly in the folder | 68,600 | 19.77 GB |
| Current, listed in a catalog | 67,584 | 19.25 GB |
| **Not in any catalog (probably stale)** | **1,016** | **0.52 GB** |
| Of those: older version of a current bundle | 888 | 0.44 GB |
| Of those: name unknown to the catalogs | 128 | 0.08 GB |

- By catalog: `catalog.json` 40,605 files (17.09 GB), `Binary_catalog.json` 15,575 (2.13 GB, WebP and other images), `Json_catalog.json` 11,404 (0.03 GB, story and voice JSON).
- Only one catalog bundle has no cache file: `data_assets_data/fontmaterial/advfontmaterialdata.bundle`.
- The 1,148 CSV rows without a cache file do not matter: none of them is in a current catalog. 1,275 CSV rows are not in a catalog at all, so the CSV also lists old versions.
- 702 bundle names have more than one version in the cache, up to 5. The game has its own cleanup code (`ClearAllAssetBundlesOldCacheAsync` in `AssetBundleCacheFacade.cs`). When it runs was not checked.

## Moving the data to another drive (optional)

If you want the downloaded data off `C:`:

1. Close the game.
2. Move `C:\Users\<user>\AppData\LocalLow\dmm\ロススト` to the target drive.
3. Create a junction at the old path: `mklink /J "C:\Users\<user>\AppData\LocalLow\dmm\ロススト" "<new path>"`.

The same works for `LocalLow\Unity\dmm_ロススト`.
