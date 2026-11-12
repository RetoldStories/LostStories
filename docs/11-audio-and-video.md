# Audio and video (CRIWARE)

Updated 2026-11-12. Audience: you and Claude. Related: [Game data](10-game-layout.md), [Tools](50-tools.md).

## In short

- **Decoding is not needed for our server or the translation** (decided 2026-11-12, no redubbing). The game decrypts the original files itself. Decoding is a low-priority translation aid only: checking videos for burned-in text, voice context for the translator.
- **The key is `9182735170`.** It decodes voices, BGM, sound effects and the masked `.usm` videos.
- **All voices are decoded** to FLAC in `work/voice/` (81,898 files, 18 GB, 2026-11-10). BGM and sound effects are not.
- **All 307 videos decode** with WannaCRI and ffmpeg (tested 2026-11-06, no MP4 set kept).

## File types

| Type | Magic | Content |
|---|---|---|
| `.acb` | `@UTF` | Cue sheet (names of the lines) |
| `.awb` | `AFS2` | Wave bank with the HCA audio, encrypted (cipher type 56) |
| `.usm` | `CRID` | Sofdec2 video, VP9 1080p, video stream masked. 11 files also carry audio (ADX, not encrypted): the endings, openings, `Movie_391051`, `KmfStory_200011_01`. Other movies get their sound from separate `.acb`/`.awb` files |

## Where the key comes from

The key is not in the code. It sits in the `CRIWARE` prefab inside the install's `ロススト_Data\resources.assets` (GameObject path_id 1696, MonoBehaviour 5980), read as raw bytes with UnityPy (a one-off script (removed 2026-11-13, in git history)).

## How it was verified

- **Voices:** decoded with the key: speech (lag-1 autocorrelation 0.95). With a wrong key: noise (0.05). 24 random files across all 13 sound categories behave the same way, so one key serves everything. vgmstream has the key built in and handles the per-file subkey itself.
- **Video:** `wannacri extractusm <file> -k 9182735170` removes the mask. The VP9 output decodes in ffmpeg with no errors. Some files share content under different names (`Digest_190102` = `Movie_101011`).

## Voice batch decode (2026-11-10)

`cgls media voice` decoded all 1,561 voice banks (copies, about 85 minutes): `work/voice/<folder>/<bank>/<cue name>.flac`, with `work/voice/_manifest.tsv`.

- **10 banks are marked `check`.** They are single-line banks for which vgmstream prints no subsong count. Each produced its one file, so they are fine (inferred, not listened to).
- **442 lines (in 313 banks) score low** on the speech-or-noise check. Probably breaths and short shouts. **Unverified until someone listens.**
- FLAC takes about 3 times the space of the original banks (5.6 GB in, 18 GB out).

## Commands

- Voice: `tools\vgmstream-win64\vgmstream-cli.exe -S 0 -o "?n.wav" <bank>.awb` (the `.acb` beside it supplies the line names).
- Video: `tools\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>`, then `ffmpeg -i <x>.ivf -c copy <x>.mp4`.
