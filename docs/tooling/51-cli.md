# Our CLI and scripts

- **All our analysis tools are one command, `cgls`**, from the project `tools/` (since 2026-11-13). It replaces the loose scripts in `scripts/`, which are removed (they stay in git history).
- A hatch environment (`tools` in the root `hatch.toml`) with a `src` layout and the version as `__version__` in `tools/src/cgls/__init__.py` (0.5.0 since 2026-11-21; 0.4.0 on 2026-11-18: the commands that build the server's data and its certificate moved to `offline-server`). Command line with **Cyclopts**.
- Every command only reads the game folders. Outputs go to `local/work/` (defaults) or `local/backup/`.
- Our server is a separate project, `server/`, with its own command line for everything that runs or builds the server: `cargo manager serve`, `bootstrap` (before: `prepare`) and `certs` ([below](#our-server-server)).

## Setup and use

| Step | Command (from `<repo>`) |
|---|---|
| Create or update the environment | `hatch env create tools` (creates `.venv\tools`, ignored by git; hatch writes `pylock.tools.toml`, which is tracked) |
| Run | `hatch run tools:cgls <group> <command>` (written `cgls <group> <command>` below) |
| Help | `hatch run tools:cgls --help`, `... <group> --help` |
| Version | `hatch run tools:cgls --version`; raise `__version__` in `tools/src/cgls/__init__.py` for a release |

Run it from the project root: relative defaults such as `local/work/server/offline` are resolved there, or against `CGLS_ROOT` if that is set. The game locations are fixed in `cgls/paths.py`.

Dependencies: `cyclopts` 5.4, `UnityPy` 1.25.4, `Pillow` 13, `brotli` 1.2 (the versions already in use before, nothing new). Development: `basedpyright` 1.40.2 (since 2026-11-16, your OK).

**Type checking** (since 2026-11-16): `hatch run tools:types`, strict, settings in `tools/pyrightconfig.json`. Every function has types. UnityPy and brotli have no type information, so their objects are typed `Any` where our code receives them. The contributor script is checked like the rest, as Python 3.12 (its own settings for Python 3.8 and for the mitmproxy script were dropped on 2026-11-18).

## Commands

The groups follow the sections of this book (since 2026-11-17): the game, translation, the server project (analysis and the test VM), contributors, the backup. Since 2026-11-18 the commands that build the server's data (`server webapp`, `web-files`, `quests`, `training`, `gacha`, `game filelist`) and its certificate (`server certs`) are `offline-server prepare` and `offline-server certs`. The source of each group is in `tools/src/cgls/<group>/`.

| Command | What it does | Default output |
|---|---|---|
| **game** | | |
| `cgls game catalog-index` | Maps every catalog bundle to its cache file | `local/work/game/index/bundles.tsv` |
| `cgls game textassets OUT BUNDLE...` | Writes every TextAsset of the given bundles (for example the prologue battle files) | `OUT/<name>.json` |
| `cgls game affectors` | Affector code table and parameter positions (decompiled code in `local/work/game/src`) | `local/work/server/offline/affector_*.tsv` |
| `cgls game battle-ui` | Battle UI and Timeline classes | `local/work/server/offline/battle_ui_classes.tsv` |
| `cgls game strings` | Japanese string literals a player may see | `local/work/server/offline/code_japanese_strings.tsv` |
| **translation** | | |
| `cgls translation story-json [--filter]` | Copies the JSON bundles and extracts story and voice JSON | `local/work/game/story/json` |
| `cgls translation export` | Every story line with speaker and place | `local/work/game/story/lines.tsv` |
| `cgls translation fields` | Story command types and their fields | `local/work/server/offline/story_command_fields.tsv` |
| `cgls translation timeline` | Timeline tracks and caption lines in the prefab bundles | `local/work/server/offline/timeline_*.tsv` |
| `cgls translation caption-match` | Which caption lines also appear in the story JSON | `local/work/server/offline/caption_story_match.tsv` |
| `cgls translation image-sheets [GROUP...]` | Contact sheets of the web images (groups `jp`, `text`, `ttl`, `banner`, `number`, `btn`, `icon`, `bg`, `none`) | `local/work/scratch/image-review` |
| `cgls translation textures SPEC... [--out DIR]` | Texture list and contact sheets per bundle group | `local/work/game/bundle-textures` |
| `cgls translation voice SOUND` | Voice banks to FLAC, resumable (needs vgmstream in `local/downloads/` and ffmpeg) | `local/work/game/voice` |
| **server** | | |
| `cgls server endpoints JS` | Endpoints, page models and native commands from a merged JS folder (analysis; the server no longer reads its `models.tsv`, it takes the model kinds from the web app's `storageKey.js`, 2026-11-18) | `local/work/server/offline/*.tsv` |
| `cgls server events` | Expedition quest ids to story events, event map groups | `local/work/server/offline/expedition_events.tsv`, `event_map_groups.tsv` |
| `cgls server vm push [--game]`, `scripts`, `game`, `cert`, `bepinex`, `gpu-driver` | Push files (`push` = scripts, cert and BepInEx in one go, `--game` adds the zips, `--gpu-driver` the NVIDIA driver) into the Hyper-V test VM with `Copy-VMFile` (VM running, Hyper-V Administrators). Guest scripts are package data in `cgls/server/vm/guest/`. Details: [Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md#tooling) | Guest `C:\cgls-transfer\`, `C:\Games\codegeass\`; zips in `local/work/vm/transfer/` |
| **contrib** | | |
| `cgls contrib manifest [--out FILE] [--game DIR]` | Path, size and SHA-256 of every game content file (personal folders left out), for the contributor script below. About 27 GB to read. `--game`: the install folder (holding `ロススト.exe`), default `CGLS_GAME` or the game's settings; any other folder is refused | `local/work/game/manifests/game-manifest-<date>.tsv.gz` |
| `cgls contrib missing-battles [--out FILE]` | The battles contributors should still record, by their names in the game (default `contrib/missing-battles.md`, since 2026-12-05): battles with a finish condition and no `battle/start` answer, whose event has not closed; expeditions, the tutorial and the daily quests 501 to 504 are left out ([why](../project/95-missing-battles.md)). Reads `local/work/server/offline/` and the web app's master lists. Rerun after each import, then `contrib pack` |
| `cgls contrib pack`, `merge` | The contributor folder, merging what contributors send: see [below](#contributor-package-cglscontribcollect_game_datapy-cgls-contrib) | `local/work/contributions/package/`, `local/work/contributions/store/` |
| **backup** | | |
| `cgls backup compare LISTING OUT` | Compares the three game folders with a `7z l -slt` listing of the full backup (size, CRC32) | `OUT` |
| `cgls backup supplement DIFF OUT` | Packs added and changed files into a supplement archive, tests it (needs 7z, game closed) | `OUT` |

## Checked on 2026-11-13

Command names as they were then (before the regrouping of 2026-11-17).

Every command was run into a scratch folder and compared with the output of the old script, except three that write private data, need minutes of decoding or change `local/backup/`.

| Result | Commands |
|---|---|
| Byte-identical output | `game catalog-index`, `game textassets`, `story export`, `story fields`, `story timeline`, `story caption-match`, `quests definitions`, `quests events`, `code affectors`, `code battle-ui`, `code strings`, `web endpoints` (5 of 6 tables) |
| Differs only because the data changed | `game filelist` (the new movie of the 2026-11-12 update), `web endpoints` `web_modules.tsv` (`ArenaDeck.js` fetched after the old run) |
| Ran without error | `web files`, `web image-sheets`, `media textures`, the listing parser of `backup compare` |
| Not run, only imported | `web extract`, `media voice`, `backup supplement` |

Dropped: `catalog_resolve.py`, `read_cri_prefab.py`, `wav_check.py` (one-off checks with fixed test paths, in git history).

## Contributor package (`contrib/collect_game_data.py`, `cgls contrib`)

**The contributor script** (2026-11-17; grew out of `collect_game_files.py` of 2026-11-16) is one standalone file with inline script metadata (PEP 723: Python 3.12, `brotli==1.2.1`; since 2026-11-18 pinned with checksums in `collect_game_data.py.lock`, made with `uv lock --script`), run as `uv run collect_game_data.py [--game DIR] [--manifest F] [--known F] [--cache DIR] [--out DIR] [--list-only] [--quick] [--no-files] [--no-cache] [--captures DIR] [--version]`, or one of the backup modes below (they replace the collecting). Version: `__version__` in the script (SemVer, 0.2.1 since 2026-11-29 (the final note and the README say to upload `send-me.zip` to a file hoster and send the link), 0.2.0 since 2026-11-21, 0.1.0 before; raise it with every change handed out); it is printed in `report.txt` and written to `about.json` in `send-me.zip` (with the names of our lists compared against), and `cgls contrib merge` records it in `received.tsv` (`unknown` for older packages). It finds the install folder in `%APPDATA%\dmmgameplayer5\dmmgame.cnf` (`contents[productId=codegeass].detail.path`, verified 2026-11-17), and our lists next to itself. Three parts:

- **Game files** (standard library only): the three game folders against our manifest from `cgls contrib manifest`, as before. Which files count as game content is defined once, in the script (`included()`); `cgls contrib manifest` imports it.
- **Web cache** (needs brotli: 844 of 869 cached API answers are brotli, the rest gzip): a copy of `Vuplex.WebView\chromium-cache\Cache` only. Kept: `/web/` files by path and SHA-256; game lists of `api/page/` answers (dropped if the name matches `ACCOUNT_DATA`, now including `received…`, or the JSON holds an `ACCOUNT_FIELD`), entry by entry by a content checksum; quest and chapter objects by id and checksum, quests without the drifting `questDropLotteryInfoList`. Last check: items holding a text of the account's own `user`/`gameUser` (ids, name, comment) are left out.

- **Recordings** (2026-11-17, only with `--captures DIR`; documented in the README again since 2026-11-21, script 0.2.0: section RECORDINGS with mitmproxy install, certificate import and removal commands, administrator PowerShell for `mitmweb`, and the list of wanted recordings; it was out from 2026-11-18): every `*.flows` in DIR, read without mitmproxy (tnetstring records). Kept: the bodies of `app.lost-stories.net/api/` calls, as `captures/<recording>/NN_<call>.request.json` / `.response.json`; never headers. Left out: chat, system, auth, account, password, integrate, account relink, SNS, subscriptions, `debug`, and the payment calls `money/order`, `money/dmm/`, `money/buy`, `money/cancel` (other `money/` calls kept). Masked: every `PERSON_KEYS` id wherever it appears, and `name`, `playerName`, `comment`, `guildName`, … in any object holding such an id (friends, guild members, rankings), plus `id` of the account objects; query parameters with such names. Last check as for the cache. Tested: on our five recordings identical to the export of the former mitmproxy script `export_capture.py` via mitmdump (313 files, with the new mask applied to the old export) plus `money/init`; no unmasked person field; the mask on the cached guild pages leaves only codes and game data (15 members); training and gacha built from the merged, masked recordings equal ours. `export_capture.py` (2026-11-15, stricter: it dropped all `money/`, `friend/`, `guild/` calls) was removed on 2026-11-18; the capture guide now uses this script (in git history).

- **Backup modes** (all need 7-Zip as `7z` on the PATH except the personal ones; each is a separate run, 2026-12-05; script 0.3.0 to 0.5.0): `--backup FOLDER [--game DIR]` packs the files `included()` defines as game content into `codegeass-complete-<date>.7z.001`... (4 GiB volumes, `-mx=1`; the three folders are reached through temporary junctions, only the links are removed) and writes the `.sha256` list; `--restore FIRST_VOLUME --game NEW_INSTALL_DIR` checks the volumes, unpacks into `LocalLow\lost-stories-restore` and moves the three folders into place, never overwriting; `--backup-personal FOLDER [--with-logs]` writes the player's own data (web view profile, registry key `HKCU\Software\dmm\ロススト` via `reg export`, optionally logs) to a separate `my-private-data-<date>.zip` that the collector never reads and that is refused next to a `send-me.zip`; `--restore-personal ZIP` puts it back, never overwriting (its `reg import` is untested). Details and tests: [Backup and private data](../project/91-backup-and-privacy.md).

Output: `report.txt` (plain words), `report.tsv` (game files), `send-me.zip` (`about.json`, `game/<area>/…`, `web/…`, `lists/<name>.json`, `quests/quests.json`, `quests/chapters.json`, `captures/<recording>/…`). The cache reader, the account rules and the quest collector live in this script; the offline server keeps a copy (`offline_server/prepare/webcache.py`, since 2026-11-18), and its tests check that both agree. Contributor README: `cgls/contrib/README.txt`; guided setup: `cgls/contrib/setup.ps1` (below; the README's section THE EASY WAY describes every step, question, option, the receipt and the script's messages, and must be updated with the script); guide: [Sharing game data](../introduction/61-sharing-game-data.md).

**The guided setup** (`contrib/setup.ps1`, 2026-11-21, version 0.1.1 since 2026-11-29 (reminders name the file hoster step), 0.1.0 before, copied into the package by `cgls contrib pack`): a PowerShell script (Windows PowerShell 5.1 and 7, ASCII only) for contributors. Modes: none (install uv, optional recording setup, run the collector), `-Record`, `-TrustCertificate`, `-RemoveCertificate`, `-Uninstall`; options `-Yes` (answer y to everything; without it and without a terminal it stops, never assumes yes), `-WhatIf` (dry run), `-Folder` (default `C:\lost-stories-capture`), `-Game`. Modelled on the Nix installer (checked 2026-11-21): outline first, details on request, strict y/n without default, a `~~>` heading per step with what, why, source and undo, a receipt (`%LOCALAPPDATA%\lost-stories-setup\receipt.json`) so `-Uninstall` removes only what it installed, reminders at the end, a failure text that asks for the full output. uv: winget `astral-sh.uv`, else the official installer (asked separately); mitmproxy 12.3.1 into `<folder>\mitmproxy-env` with `uv venv` + `uv pip install`; the certificate is made by a short `mitmdump` on 127.0.0.1; trusting and removing it use the .NET `X509Store` on the current user's Root store (separate modes, your decision A); `-Record` offers to open the administrator PowerShell itself (`Start-Process -Verb RunAs`, encoded command, waits), then packs with `--captures` and offers to remove the certificate. Tested 2026-11-21 with `-WhatIf -Yes` in every mode (5.1 only), the no-terminal refusal, and the uv-missing paths (mocked, dry run); **not run for real**: the winget and installer paths, certificate import and removal, the elevated mitmweb window, mitmdump on 127.0.0.1 (no firewall prompt expected, unverified), the Ctrl+C handling in the elevated window. Test it with `-WhatIf`; to test functions dot-source it, then set `$WhatIfPreference` and `$Yes` **after** the dot-source and guard on them (dot-sourcing resets the parameters).

| Command | What it does | Output |
|---|---|---|
| `cgls contrib pack [--out DIR]` | The contributor folder, ready to zip: script, README, lock file, `known-web-data-<date>.json.gz` (checksums of our web files, master list entries, quests, chapters; no content) and the newest `local/work/game/manifests/game-manifest-*.tsv.gz` if there is one. Replaces older lists in the folder | `local/work/contributions/package/` |
| `cgls contrib merge [--no-verify] ZIP...` | First checks the zip against its own `report.tsv` (2026-11-23, cgls-tools 0.6.1; `contributions.verify_zip`): every `added`/`changed` row needs its file at `game/<area>/<path>` with the reported size, SHA-256 and a good CRC, the zip may hold no game file without a row, and a package without `report.tsv` is refused; a failing package is refused whole, nothing stored or logged (19 s for the 7 GB package of 2026-11-23: 51,826 files OK; web files, lists and quests have no hashes and are not checked; `--no-verify` skips it; tests: `cgls-tools/tests/`, `.venv\Scripts\python -m unittest discover -s tests`). Then stores each `send-me.zip` once (by checksum) in `local/work/contributions/store/`, deduplicated: quests and chapters by id (more fields wins), list entries by content, web and game files by path (a differing second version is kept out and reported); recordings once per content in `captures/<recording>-<checksum>/`; paths that escape the folder are refused. Since 2026-11-18 it only stores: `offline-server prepare` reads the store (`[prepare] contributions` and `captures`), filling gaps and never overwriting: the quests and recordings into the quest definitions (a contributed quest replaces ours only with more fields), and list entries whose id the master list lacks (id = `<name>Id`, `id`, first key or first two keys, whichever is unique); differing entries and lists without an id go to `differs.tsv` for review | `local/work/contributions/store/` (`received.tsv`) |

The server serves contributed web files from `local/work/contributions/store/web` (last `[content] web` folder). Contributed game files are stored but **not served yet**: the server reads downloads only from the game folders. **Snapshot lists:** some page lists hold the state of a moment (`eventList`, `charaBirthdayLoginBonusList`, `loginBonusList`, `viewIconList`), so merging adds their history; the client probably filters by date (unverified).

Tested 2026-11-17: on the four own cache copies the script finds 0 new quests and 5 to 33 list entries and web files that differ from our snapshot (real: newer or older versions); with a list missing 5 quests, 1 chapter, 2 web files and 3 list entries it finds exactly those in addition; no account field or own account text in any of the six outputs; game files on a fake tree with a fake settings file (added, changed, missing; no cookies, logs or `__info` packed; output in a game folder refused); merge of four outputs into a scratch copy (same zip twice skipped, conflict reported, `../` path refused, `loginBonusList` keyed by `pattern`+`day`); without brotli the web cache is skipped with a hint. Real run 2026-11-17 against our own game folders with the manifest of the same day (77,660 files, 29.45 GB, unpatched game): 0 added, 0 changed, 0 missing.

## Later

- **Textual TUI** on top of the CLI (your decision 2026-11-06, not installed, needs your OK).
- **Translation commands** (export for the translator, import, glossary from the master data) belong here when translation work starts.

## Our server (`server/`)

The Python prototype, in `server/prototype/` (its settings, rules and data are in `server/`). Its commands and environments are set in the root `hatch.toml` (commands at the top), its code style in `server/prototype/ruff.toml`. The most used, from the project root:

| Command | What it does |
|---|---|
| `cargo manager serve` | Start the server with `server.toml`; the Rust manager runs the Python core server (`hatch run server:offline-server --config server/server.toml` is that core server alone, since 2026-11-30) |
| `cargo manager bootstrap [STEP...]` | (Since 2026-11-30 this is the Rust `bootstrap`; only `web-files`, `battles` and `filelist` are ported, every other step is skipped and named in its output. Run those with the Python original: `hatch run server:python -X utf8 -c "from offline_server import cli; cli.main()" prepare <step>`.) Build what the server reads (`[content]`) from local copies (`[prepare]`: the cache copies in `local/work/web/webcache-raw/`, the captures, the contribution store). Steps, in this order: `webapp` (web app and master lists, newest of all copies; then the contributed list entries), `web-files` (every cached `/web/` file into `local/work/web/cache-web/`), `quests`, `battles` (the captured battles' `questData`, since 2026-11-18), `training`, `gacha`, `filelist` (from `raw_data`). Since 2026-11-18; before, `cgls server …` and `cgls game filelist`. Tested 2026-11-18 on the real data (scratch outputs): `quests` (4,998), `chapters`, `quests.tsv`, `training.json` and `gacha.json` byte-identical to the old commands' files; `filelist.json` identical to the old code on today's `raw_data` (the stored one is from 2026-11-08); the 33 master lists byte-identical, `_pages.json` larger (pages of all five copies). 14 lists in `local/work/web/webapp/master` (2026-11-08, clean game data) come from no current cache copy; `prepare` never deletes a list, so they stay. About 80 s for all steps |
| `cargo manager certs [HOST...]` | Local CA (made once, then reused) and the server's TLS certificate at `[server] cert` and `key`, default for `app.lost-stories.net` and the `[server]` host. Uses the OpenSSL from Git for Windows with its own minimal config (the bundled default config has a broken `v3_ca` section). Valid 397 days (Chromium limit 398). The CA must not go onto players' PCs as it is (I-032) |
| `hatch run server:test` | The tests |
| `hatch check code --fix`, `hatch check fmt --fix` | Lint with fixes, then format (ruff 0.17.5 with `server/prototype/ruff.toml`; they replace the deprecated `hatch fmt`, since 2026-11-18) |
| `hatch run server:types` | Type check (strict) |

Its documentation (the server specification and design) is in [`server/docs/`](../../server/docs/README.md); its command line is `offline_server/cli.py`.
