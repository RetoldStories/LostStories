# Game data

The install folder holds little more than the Unity player and the game code. Everything else, about 27 GB, is downloaded into `AppData\LocalLow` on the first start. The game is a Unity 2021.3.45f2 build with the **Mono** backend (the PC release), so its logic is ordinary .NET.

The asset bundles are not encrypted. Audio and video are, but the key is known: `9182735170` ([see below](#audio-and-video-criware)). Everything the game needs is on this PC, except one font bundle (fetched separately) and the data that only the server sends. Nothing was deleted.

## The three locations

- **`D:\Games\codegeass`** (575 MB): the player, base assets, and the game code in `ロススト_Data\Managed\Assembly-CSharp.dll`.
- **`C:\Users\<user>\AppData\LocalLow\dmm\ロススト`** (7.1 GB): the CRIWARE media in `raw_data` (sound 6 GB, video 1.1 GB), the Addressables catalogs, logs, and the web view's cache `Vuplex.WebView`, which is **private** (it holds your account data).
- **`C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト`** (19.8 GB): Unity's bundle cache, about 68,600 files named `<name hash>_<content hash>`.

Every media file in `raw_data` has a `<name>.info` file beside it (`type;hash;size;labels`), from which the game rebuilds its local file list ([Boot sequence](../../server/docs/31-boot-sequence.md)). Most of the sound is voices: story voices in `Voice\Adv\Main` (3 GB) and character voices in `Voice\Chara\<id>` (1.5 GB); BGM takes 0.2 GB and sound effects 0.1 GB.

To move the data to another drive, close the game, move the folder, and create a junction at the old path: `mklink /J "<old path>" "<new path>"`.

## Bundles and catalogs

The bundles are in `UnityFS` format version 7, built with Unity 2019.4.31f1. That the player is newer is normal. UnityPy reads them without any key.

Three catalogs map asset names to bundles:

- `catalog.json` lists 40,606 bundles: Live2D, sprites, backgrounds, KMF, effects and data.
- `Json_catalog.json` lists 11,404 bundles with the story and voice JSON.
- `Binary_catalog.json` lists 15,575 bundles with images stored as raw bytes.

Bundle names in the catalogs start with `{Zero.Config.Environment.URL}`, which the game expands to `https://app.lost-stories.net/ab/release/latest/StandaloneWindows64`. `cgls game catalog-index` maps every catalog bundle to its file in the cache and writes the result to `data/research/game/index/bundles.tsv`.

## Audio and video (CRIWARE)

**Decoding is not needed** for our server or for the translation (decided 2026-11-12; there will be no redubbing). The game decrypts the original files itself. Decoding is only a low-priority aid for the translator, for example to check videos for text burned into the picture, or to hear a voice line for context.

The key `9182735170` decodes everything: voices, BGM, sound effects and the masked videos. All voices are already decoded to FLAC in `data/research/game/voice/` (81,898 files, 18 GB, done 2026-11-10); BGM and sound effects are not. All 307 videos decode with WannaCRI and ffmpeg (tested 2026-11-06; no MP4 copies were kept).

The file types:

- **`.acb`** (magic `@UTF`) is a cue sheet: the names of the lines.
- **`.awb`** (magic `AFS2`) is a wave bank with the HCA audio, encrypted (cipher type 56).
- **`.usm`** (magic `CRID`) is a Sofdec2 video, VP9 at 1080p, with the video stream masked. Eleven of them also carry their own audio (ADX, not encrypted): the endings, the openings, `Movie_391051` and `KmfStory_200011_01`. The other movies get their sound from separate `.acb` and `.awb` files.

**Where the key comes from:** it is not in the code. It sits in the `CRIWARE` prefab inside the install's `ロススト_Data\resources.assets` (GameObject path_id 1696, MonoBehaviour 5980) and was read from the raw bytes with UnityPy, by a one-off script that was removed on 2026-11-13 (it is in the git history).

**How it was verified:** voices decoded with the key sound like speech (a lag-1 autocorrelation of 0.95), while a wrong key gives noise (0.05). Twenty-four random files across all 13 sound categories behave the same way, so one key serves everything; vgmstream has the key built in and handles the per-file subkey itself. For videos, `wannacri extractusm <file> -k 9182735170` removes the mask, and the VP9 output decodes in ffmpeg without errors. Some videos share their content under different names (`Digest_190102` is the same as `Movie_101011`).

**The voice batch (2026-11-10):** `cgls translation voice` decoded all 1,561 voice banks from copies in about 85 minutes, into `data/research/game/voice/<folder>/<bank>/<cue name>.flac` with a manifest in `data/research/game/voice/_manifest.tsv`. FLAC needs about three times the space of the original banks (5.6 GB in, 18 GB out). Two things are worth knowing:

- Ten banks are marked `check`: they hold a single line, for which vgmstream prints no subsong count. Each produced its one file, so they are probably fine (inferred, not listened to).
- 442 lines in 313 banks score low on the speech-or-noise check. They are probably breaths and short shouts, but this is unverified until someone listens.

**Commands:** for a voice bank, `data\downloads\vgmstream-win64\vgmstream-cli.exe -S 0 -o "?n.wav" <bank>.awb` (the `.acb` beside it supplies the line names). For a video, `data\downloads\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>`, then `ffmpeg -i <x>.ivf -c copy <x>.mp4`.

## Game updates

### 2026-11-12: a content update only

This was verified against the backup: `cgls backup compare` (now the `game-backup` skill) compared every file in the three locations with the backup of 2026-11-06, first by size, then by CRC32. The full list is in `data/research/updates/update-2026-11-12/diff-vs-backup.tsv`.

**The program did not change.** `D:\Games\codegeass` is byte-identical apart from `debug.log`, so `Assembly-CSharp.dll` and the decompiled code in `data/research/game/src` are still current.

**Eleven bundles were replaced** by new versions under the same names, about 0.5 MB in total; the old versions are still in the cache. Seven are images of pilot 405001 (`pilot_405001_*`: situation images, battle portraits, a cut-in), three are battle map data (`battlemapdata_1102001` to `_1102003`), and one is the battle UI widget for arena enemy icons (`arenaenemyuniticon`).

Also part of the update:

- One new movie, `raw_data\Movie\Adv\MemorialMovie_391051.usm` (11 MB), the first file named `MemorialMovie`. It is not decoded yet.
- The three catalogs changed content but kept the same bundle counts, and `asset-bundle-hash.csv` gained the 11 new hashes.
- In the web app (checked with the game closed), no JS, template or CSS file changed. Forty-three images were in no earlier copy: 28 affiliation icons, main story chapter panels and buttons `0652` to `0655`, entangle chapter `205`, the gacha `1804` banner and title, event mission tab `1528`, and a ticket item. `announcement_digest.json` has one new announcement (id 2769). Whether these images are new on the server or only newly cached is not known. They were merged into `data/build/web-files` (source label `live-2026-11-12`), with a raw copy in `data/sources/webcache/live-2026-11-12` (**private**).
- The story JSON did not change (`Json_catalog.json` lists the same bundles), so the new chapter panels did not bring new story text into the cache.

The other differences were not part of the update: the web view's cache (private), logs, Unity analytics files, and the three BGM banks downloaded on 2026-11-08. A recheck with the game closed gave the same result. The update is backed up in the supplement archive `data/backup/codegeass-update-2026-11-12.7z` ([Backup](../project/91-backup-and-privacy.md)). `data/research/game/index/bundles.tsv` was rebuilt from the new catalogs; `advfontmaterialdata.bundle` is still the only catalog bundle missing from the cache.

## Stale cache files

Checked on 2026-11-06 against all three catalogs, and **reported only; nothing was deleted.** Of the cached bundle files, 67,584 (19.25 GB) are listed in a catalog and therefore current. Another 1,016 files (0.52 GB) are in no catalog and probably stale; 888 of them (0.44 GB) are older versions of current bundles. The game has its own cleanup code (`ClearAllAssetBundlesOldCacheAsync`); when it runs was not checked.

## What is missing

From the audit of 2026-11-09, updated 2026-11-10. Before the update of 2026-11-12, the game folder, the bundle cache and `raw_data` matched the backup, and all 4,387 files in the rebuilt file list existed with the right size. What is missing:

- **`advfontmaterialdata.bundle`**, the font material for the story's speaker text: the only catalog bundle not in the cache. It was fetched on 2026-11-09 to `data/sources/fetched/bundle-test/`. It was built with an older Unity and its MD5 does not match the catalog hash, so whether the game accepts it is untested.
- **Seven master lists** for event and guild screens that were never opened (`guildRequestItemList`, five raid and multi-front lists, and `cardExpList`). Only the server sends them; they need a capture or a live test.
- **About 20 page answers** of screens never opened (events, guild search, the tutorial). They show the real answer shapes our server needs and can only be had by playing those screens during a capture.

All announcement images are fetched (2026-11-10 and 2026-11-12). **Not missing** either: 38 `.png` references sit in stylesheets that nothing loads, 21 images do not exist on the server (it answers HTTP 403), and the 79 debug and test web files are out of scope by your decision (2026-11-09).

What **cannot be checked offline**: images whose names are built at runtime, story text the server might send, and the answers to `POST` requests, which are never cached.
