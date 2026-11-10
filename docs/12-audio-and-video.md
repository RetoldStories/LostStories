# Audio and video (CRIWARE)

Date: 2026-11-05, updated 2026-11-08. Audience: you and Claude. Related: [Game layout](10-game-layout.md), [Code findings](13-code-findings.md), [Tools](30-tools.md).

**The HCA key is `9182735170`. It decodes voices, BGM, sound effects and the masked `.usm` video.** This page is the one place for it.

## File types

| Type | Magic | Observations |
|---|---|---|
| `.acb` | `@UTF` | Cue sheets. Plain table format. |
| `.awb` | `AFS2` | Wave banks, version 2, alignment 2. |
| `.usm` | `CRID` | Sofdec2 video, e.g. `Ending_Part1.usm` (60 MB), `Ending_Part2.usm` (89 MB). |

- **Voice HCA streams are encrypted.** `Voice\Adv\Main\Main_101000_1_0.awb` has 40 entries, each an HCA header with the mask applied and `ciph` = 56 (0x38, keyed). The key is not stored in the files, but in the install (see "HCA voice key origin" below). vgmstream applies any per-file subkey itself.
- BGM and sound effects are encrypted too: all 9 samples tested on 2026-11-06 are type 56. An early sample, `Bgm\Adv\bgm_001.awb`, read as `ciph` = 0 (reason not re-checked).
- The Sound config file is `StreamingAssets\LocalSound\Config\Zero.acf`. The install also ships a few local sounds under `StreamingAssets\LocalSound` (title BGM, system SE, voice set `100`).
- The key is not set in managed code. It sits in the `CRIWARE` prefab, see below.

## Decoding tests (2026-11-05)

**Voice key: verified.** Test file: `Voice\Adv\Main\Main_101000_1_0.awb` (copy in `work/audio-test/`), subsong 1, decoded with `tools\vgmstream-win64\vgmstream-cli.exe`. The key goes in a text file named `.hcakey` next to the AWB.

| Key file | Result (lag-1 autocorrelation, speech is high, noise near 0) |
|---|---|
| `9182735170` | 0.946, clean speech, 6.8 s |
| none | 0.946, byte-identical to the line above |
| `1234567` (wrong) | 0.046, noise |

So `9182735170` is the correct HCA key. Listening to the result by ear has not been done.

**Tested more widely on 2026-11-06:** 24 random `.awb` files across all 13 sound categories (BGM, sound effects, story, character, prologue, tutorial voices), first subsong of each, on copies. All are cipher type 56. With this key all score 0.87 to 0.997, and with a wrong key all are noise (-0.12 to 0.15). So one key works across categories, and vgmstream handles any per-file subkey on its own. The other files and subsongs are untested.

**Why it works with no key file (answered):** `vgmstream-cli.exe` contains the key's 8-byte value, so it is in its built-in key list. A wrong `.hcakey` overrides that list.

**Videos: masked, and decoded with the same key (verified 2026-11-05).** Test file: `Movie\Adv\Movie_101011.usm` (copy in `work/audio-test/`).
- Contains 65 `@SFV` video chunks, no audio. Video is VP9, 1920x1080, 60 frames, 24000/1001 fps, 2.5 s.
- Raw reassembly of the chunks: ffmpeg decodes 0 frames. So the video **is masked**.
- `wannacri extractusm Movie_101011.usm -k 9182735170 -o <dir>` removes the mask. The output IVF decodes in ffmpeg with no errors (60 of 60 frames), and `ffmpeg -c copy` turns it into an MP4. A frame at 1.8 s shows real anime content. **The same key `9182735170` works for video and voice.**
- Tool: WannaCRI 0.3.3, installed in `tools\wannacri\.venv` (see [Tools](30-tools.md)).

**More video tests (2026-11-05, copies in `work/video-test/`):**

| File | Result |
|---|---|
| `GachaTop\Digest_190102.usm` | VP9 1080p, 60 frames, decodes. **Byte-identical** (same md5) to the first test clip `Movie_101011`, so some files share content under different names |
| `Battle\PlayerSkill.usm` | VP9 1080p, 57 frames, decodes, frame shows the "PURGE." effect |
| `KmfStory\KmfStory_200011_01.usm` | VP9 1080p, 16 frames, decodes. Has an audio track: **ADX 4-bit ADPCM, 48 kHz stereo, not encrypted** (header flag 0x13 = 0). `vgmstream-cli` decodes the `.sfa` to a real WAV (autocorrelation 0.985) |

Scan of all 307 original `.usm` files (read-only, chunk headers only): almost all are **video only**. Files with an `@SFA` audio chunk: `Ending_Part1-4`, `MemorialEnding_Part1-2`, `Opening`, `Opening_Part2`, `LowLevel\Opening`, `Adv\Movie_391051` and `KmfStory_200011_01`. So movie sound normally comes from the separate `.acb`/`.awb` files, not from the `.usm`.

**Large file (2026-11-06):** `Ending_Part2.usm` (85 MB) extracts in about 16 s. VP9, 1920x1080, 8,820 frames, 29.97 fps, 294.294 s. ffmpeg decodes it with no errors. Its ADX audio is 48 kHz stereo and 294.292 s, so the lengths match. Playing both together has not been watched.

**Batch test (2026-11-06): all 307 `.usm` files extract with WannaCRI and decode fully in ffmpeg with no errors**, on copies that were deleted afterwards. 11 have an audio track, matching the earlier scan. No MP4 set was kept. A full batch takes minutes at 6 parallel jobs.

## Voice batch decode (2026-11-10)

**All 1,561 voice banks under `raw_data\Sound\Voice` are decoded to FLAC: 81,898 files, 18 GB, in `work/voice/<folder>/<bank>/<cue name>.flac`.** Script `scripts/voice_batch.py` (6 jobs, about 85 minutes). Each bank was copied to `work/voice/_tmp`, decoded with vgmstream (all subsongs, named by the ACB cue name), converted to FLAC with ffmpeg, and the copy removed. The game files were only read. BGM and sound effects were not decoded.

- **Manifest:** `work/voice/_manifest.tsv` (bank, status, subsongs, files, lines with low autocorrelation).
- **10 banks are marked `check`:** each has exactly one file, but vgmstream printed no subsong count for them, so the script counted 0. They are single-line banks (for example `Main_101012_4_0`, `Tutorial_TU0307_1`). Not an error (inferred from the file count, not listened to).
- **442 lines in 313 banks score below 0.5** on the speech-or-noise check (lag-1 autocorrelation of the first second). Probably breaths, shouts or short noises rather than decoding errors, since the same banks decode cleanly otherwise. **Unverified**, nobody has listened yet.
- Size: FLAC is about 3 times the AWB size (5.6 GB in, 18 GB out), more than the first estimate of 16 GB.

### USM structure check (2026-11-05)

Compared the format described in [donmai's writeup](32-existing-tooling.md#further-reading-added-2026-11-05) with `KmfStory_200011_01.usm` (copy). Everything checked matches (verified):

| Claim in the writeup | Our file |
|---|---|
| Chunk = 8-byte header (id, size) plus 24-byte payload header, big-endian | Parsed fine with that layout |
| Payload offset is always `0x18` | `0x18` in every chunk |
| Payload types 0 stream, 1 header, 2 section_end, 3 seek | All four present for `@SFV`, types 0, 1 and 2 for `@SFA`, `CRID` only type 1 |
| Frame rate field is 30 for non-stream chunks | 30 |
| Audio stream chunks use 2997 | 2997 |
| Video stream chunks use 100 times the fps | 2997 in this file (so 29.97 fps by that rule; not compared with the IVF header) |
| `CRID` has channel 0 and appears once at the start | Yes |
| Dictionary payloads start with `@UTF` and an offset table | Yes. The header here: rows at 77, strings at 149, data at 464, name at 7, 9 fields, row size 24, 3 rows |

The `CRID` table is named `CRIUSF_DIR_STREAM`. Its 9 fields: `fmtver`, `filename`, `filesize`, `datasize`, `stmid`, `chno`, `minchk`, `minbuf`, `avbps`. The table has 3 rows, but I did not decode the row values (unverified what they describe). No field is named like a key or mask, so the mask is not announced in this table.

## HCA voice key origin (found 2026-11-05)

The key is not set in code. `Zero.Addresses/Cri.cs` names the prefab `Prefabs/Common/CRIWARE`. That prefab is **not in a bundle**. It is the GameObject `CRIWARE` (path_id 1696) in the install's `ロススト_Data\resources.assets` (read-only, via UnityPy). Its CRI MonoBehaviour (path_id 5980) holds these serialized strings (raw bytes, because UnityPy's type tree did not match):

| Field (guessed from position) | Value |
|---|---|
| Streaming assets folder | `StreamingAssets` |
| **Decryption key** | **`9182735170`** |
| Sound folder | `Sound/Cri/zero_sound` |
| ACF file (second component, path_id 6018) | `LocalSound/Config/Zero.acf` |

`9182735170` was confirmed as the HCA key (see above). The field names in the table are still guessed from the standard `CriWareInitializer` layout.
