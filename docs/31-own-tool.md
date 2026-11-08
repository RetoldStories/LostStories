# Wishlist: own tooling

Date: 2026-11-05. Audience: you and Claude. Related: [Progress](00-progress.md), [Audio and video](12-audio-and-video.md).

**Goal (your request, 2026-11-05):** write our own Python or Rust script, ideally with a TUI, for the repeated tasks instead of one-off commands. Not started.

Candidate tasks for the tool:

| Task | Status of the know-how |
|---|---|
| Decode voices (`.awb`/`.acb` to WAV or FLAC) with key `9182735170` | Works with vgmstream, see [Audio and video](12-audio-and-video.md). Batch run deferred by you |
| Decode `.usm` videos (remove the video mask, remux to MP4) | Works for one clip with WannaCRI, see Code findings. Our script could wrap it or reimplement it |
| Map catalog entries to cache files (`<hash1>_<hash2>`) and extract assets | **Works**: `scripts/catalog_index.py` (2026-11-06). Extraction exists for JSON only |
| Compare the cache with the catalogs (report only, never delete) | Done once in a throwaway script, results in [Game layout](10-game-layout.md) |
| Browse and search story text and data | Data is ready in `work/story/lines.tsv`. A good first use for a TUI |
| Export story text to a translation table | **Works**: `scripts/export_story_text.py` (2026-11-06) |
| Extract the web app and game data lists from the cache | **Works**: `scripts/webcache_extract.py` (2026-11-06) |
| Build a glossary from official English names | Not started. Data in `work/webapp/master/` |

**Language: Python (your decision, 2026-11-06).** The hardest step, reading Unity bundles, already works with UnityPy, and WannaCRI and the existing `scripts/` are Python too. Any in-game plugin will be C# regardless.

**Shape (recommendation, not yet decided):** CLI first, adding a TUI once the commands are stable.

**TUI framework (your decision, 2026-11-06):** use [Textual](https://textual.textualize.io/). It is not installed yet, and installing it still needs your OK. Your earlier note named `ratatui` for a Rust TUI, which no longer applies unless a part moves to Rust.


## Existing scripts (`scripts/`)

Hard-coded paths, all tested 2026-11-06 unless noted. Run with `tools\unitypy\.venv\Scripts\python.exe -I` where UnityPy is needed.

| Script | Purpose |
|---|---|
| `catalog_index.py` | Maps all catalog bundles to cache files |
| `catalog_resolve.py` | Decodes the catalog entry and bucket tables (asset to bundle dependency). Found that `Prefabs/Common/CRIWARE` has no bundle |
| `extract_json_bundles.py` | Copies JSON bundles to `work/` and extracts them. Needs UnityPy |
| `export_story_text.py` | Exports Japanese strings to a table with statistics |
| `webcache_extract.py` | Extracts the web app and game data lists from the web cache, dropping account data |
| `read_cri_prefab.py` | Reads the raw bytes of the `CRIWARE` prefab and prints strings (finds the HCA key). Needs UnityPy |
| `wav_check.py` | Speech-or-noise check for a decoded WAV (lag-1 autocorrelation). Needs `work\audio-test\{withkey,nokey}.wav` |
