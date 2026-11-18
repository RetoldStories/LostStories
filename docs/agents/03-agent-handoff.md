# Agent handoff

Notes for AI agents picking up this project: where the work stands, how a screen of our server is built and tested, the pitfalls met so far, and the open technical questions. People read [Status and next steps](../introduction/00-progress.md) instead.

## Start here

1. `CLAUDE.local.md` (repo root): the rules. MUSTs: never delete game data; no tool installs, package downloads, game host contact or game start without the user's OK; commit only when asked, Conventional Commits, no attribution footer.
2. This page, then [Tooling reference](02-tooling-reference.md) (paths, commands, facts).
3. Server work: `offline-server/docs/README.md` and the spec page of the screen at hand.
4. Status for humans and the user's pending decisions: [Status and next steps](../introduction/00-progress.md).

## Current state (2026-11-18)

- Last commit `9052364` (2026-11-18). Uncommitted: I-32 noted (local CA on players' PCs, high priority before the first public release; issue 032). Being discussed, not decided: moving the server's commands from `cgls` into the `offline-server` CLI (`serve`, `prepare [steps]`, `certs`; VM commands stay in `cgls`, user 2026-11-18). Old command names in the project log stay as they were.
- **Built 2026-11-18, not tested in the game: Kallen's bonus KMF (I-5, issue 024).** New rule `bonus_kmfs` in `rules/gacha.toml` (cardId = knightmareFrameId; 103048 = 2820 ボールス); `gacha.configure` builds card-entry fields from master (first part by `sortKey`: matches 114 of 126 captured), captured bonus wins; `rules.read` rejects unknown card/KMF or KMF without parts. Unit tests 92 OK (3 new).
- **Built 2026-11-17, not tested in the game: quests without battles** (`quests.py`, spec `offline-server/docs/46-quests.md`). Defs `[content] quests` = `work/offline/quests/` (`quests.json` 4,980, `chapters.json` 66; `cgls server quests` now reads `work/captures/*` too). Rows stored without `quest`/`chapter` objects, added on answer via `actions.VIEWS`/`actions.view`. Opening: `requiredQuestId` + `previousOnlyStoryQuestId` cleared, `openDate` passed, MAIN only; `CANDIDATE` (extras, `candidateQuestId` cleared first) → `OPENED`, rule checked on 4 cache copies; on pages reading `userQuestList`/`userChapterList` and after clears. `quest/story/end` +`rewardOnlyStory` `PRESENTED_MONEY`. Fixed user: `cleared_up_to` (replaces `quests`, breaking for database overrides) = 102022 → 87 cleared, opens 102023 + 2-21; **needs `--reset-fixed-user`** in the VM. Replay check of 11 captured story ends: scratch script, all equal. Battles (I-6, issue 031) next; battle results only via mitmproxy capture (POST answers are not in the web cache).
- **Game patch of 2026-11-16 applied 2026-11-18, I-1 closed:** no game content changed: all 8,766 `raw_data` files re-downloaded byte-identical (09:28-09:32), `asset-bundle-hash.csv` same lines in a new order, no bundle or program change, DMM version 1.6.11; backup still current ([Backup](../project/91-backup-and-privacy.md#the-patch-applied-2026-11-18)). Manifest `work/game-manifest-2026-11-18.tsv.gz` (started 09:36, after the game closed). Live cache copied to `work/webcache-raw/live-2026-11-18` (Cache only): `cgls server quests` → 4,998 quests (+18: ch. 54 ep. 2-13, ch. 55 ep. 1 + extra 1, extras ch. 43-45); the user reran `server webapp` and `contrib pack` the same day.
- **Contributor package (2026-11-17, grew out of the game file sharing of 2026-11-16; tidied 2026-11-18):** one script `cgls-tools/src/cgls/contrib/collect_game_data.py` (`uv run`, PEP 723, Python `==3.12.*`, `brotli==1.2.1`, lock `collect_game_data.py.lock` from `uv lock --script`) for game files + web cache (web files, game lists, quests, chapters; no account data), README `cgls/contrib/README.txt`, guide `docs/introduction/61-sharing-game-data.md` (guide 60 covers recording only); `cgls contrib pack` (folder `work/contrib/`, zip it by hand) `|merge|manifest [--game]` (store `work/contributions/store/`, fills gaps, `differs.tsv` for review; no `apply` since 2026-11-18: `server quests` reads the store via `quests.build()`, `server webapp` re-adds stored list entries via `contributions.apply_lists()`; store paths in `paths.py` `CONTRIB_STORE|QUESTS|CAPTURES`, `GAME_ROOTS = default_roots()` of the script; cgls-tools 0.3.0). Tested on our cache copies, a fake tree and scratch merges; real run 2026-11-17 against our folders: 0 added/changed/missing. Script `__version__` 0.1.0 (SemVer; in `report.txt`, `about.json` in the zip, `received.tsv`); README without recordings (code kept, marked not used yet), with `--out`, `--version`, `brotli==1.2.1`; `export_capture.py` removed. After a game update: `cgls contrib manifest`, then `cgls contrib pack`. Ready to hand out; how contributors send it is the user's (I-3). Known quirk: `merge` counts equal quests again (tie → newer replaces). Contributed game files are not served yet. Recordings: `--captures DIR` (prepared, not used yet; tnetstring reader, person mask by object, `CAPTURE_SKIP`), described in guides 60 and 61 only; merged into `store/captures/<rec>-<hash>/`, read by `server quests|training|gacha`.
- Real game runs against our server in the Hyper-V VM, route B (BepInEx plugin, live game log in `offline-server/data/game.log`). Fixed user on (`[login] fixed_user`).
- **Built and tested in the VM:** main menu (`MyPage`), profile, training (all actions but reset), gacha (pulls, pick-ups, rates popup, bonus KMFs), exchange, present box, decks (save, save list), `money/init`. Spec pages `offline-server/docs/41`–`45`.
- **Built 2026-11-16, not tested in the game:** stamina (`stamina.py`: `item/use`, `money/use`, refill on pages; fixed user needs `--reset-fixed-user` for its pizza); 10-pull shuffle. Server times are Japan time now (`store.now()`, `store.JAPAN`); compute daily resets in `JAPAN`.
- **Built, not tested in the game:** training reset; ★4 and normal ticket banners; receiving a single present; a present pilot not yet owned; menu present badge; deck rename; reopening the deck screen.
- **Done 2026-11-17:** I-27. Default rules `offline-server/rules/*.toml` (no code defaults). Overlay database `database.py` (`[database] kind = "files"`, `path = "data"`: `accounts/`, `rules/<topic>.toml` partial, `pilots/<cardId>.toml`, `kmfs/<id>.toml`; `Database` protocol for a later SQL kind). `rules.py`: merges defaults + changes, `rules.current()`, `rules.refresh()` per `/api/` request, `rules.on_change` rebuilds gacha and training, `rules.master_list()` applies pilot/KMF changes. `[server] accounts` removed. Not tested in the game. Player data as JSON files (2026-11-16), sqlite accounts copied and verified (2026-11-17).
- **Done 2026-11-17:** I-29. `issues/NNN-slug.md` (header: title, state, labels, closed, commits, register), 001–020 closed, 021–030 open; format in `issues/README.md`. Server/plugin work only, no findings, no VM tooling.
- I-28 (GitHub preparation) shelved by the user 2026-11-17; scan findings and pending decisions in its entry in `docs/project/92-issues.md` (Later).
- **Next:** quests and battles (suggested; ask the user first). Data: quest definitions `work/offline/quests/` (main story quests missing there are embedded in captured `userQuestList` rows), battle format `offline-server/docs/35-battle-start-format.md`, six real `battle/start`/`battle/end` pairs plus `battle/skip`, `quest/story/end`, `item/use` (`work/captures/event1740/`, `event1740-battles/`); the rules seen (drops at start, ACP at end, first-clear rewards) in `offline-server/docs/33-actions.md#quests-and-battles-as-captured-2026-11-14-to-16`; events `docs/server/34-events-and-quests.md`.

## Building a screen (the loop used so far)

1. Client code: page in `work/webapp/app/web/js/<area>/<Page>.js` (`needModelIdObj`, page fields from `getPageJson()`), views in `js/view/<area>/`, templates in `template/`, action paths in `js/system/apiPathMapping.js`. Unity side: `work/src` (decompiled).
2. Real data: split captures in `work/captures/*/` (`NN_<path>.request.json`/`.response.json`); split a new `.flows` with a script reading it via `tools\mitmproxy\.venv\Scripts\python.exe` (`mitmproxy.io.FlowReader`). Master lists `work/webapp/master/`.
3. Spec page `offline-server/docs/NN-<screen>.md` (verified / inferred / unknown), listed in `offline-server/docs/README.md` and `docs/server/40-server-docs.md`.
4. Module in `offline-server/src/offline_server/`, actions via `@action("group/name")`; import in `server.py` with `# noqa: F401` if only imported for registration. Tests in `offline-server/tests/`, standard library `unittest`; check registration through the server.
5. `hatch check code --fix`, `hatch check fmt --fix`, `hatch run basedpyright` (strict, must stay at 0 errors), then `hatch run python -m unittest discover tests` (from `offline-server/`). Read what "N fixed" changed. New code: types on every function; JSON as `wire.Json`, bodies as `wire.Body`; read fields of a body with `wire.as_json`, `json_list`, `json_obj`.
6. Compare with captures where possible (field by field, every entry, not just the first).
7. User tests in the VM; check the logs (below). Record the result in the spec page (`### VM test YYYY-MM-DD`), `docs/project/90-log.md`, this page.
8. Commit only when asked, in topic chunks. For files mixing topics: stage per-commit versions with `git hash-object -w --stdin` + `git update-index --cacheinfo`, test each staged state from `git checkout-index -a --prefix=<scratch>/`.

## Checking a VM test

- Server calls since the last start: `data/server.log` after the last `listening on` line; filter `/api/`, `-> [45]\d\d`, `unhandled`, `client error report`, `game:`.
- Game errors: `data/game.log` lines at `ERROR`/`CRITICAL` with stack traces; Unity class names map to `work/src`.
- Account state: `offline-server/data/accounts/<snsUserId>.json` (`objects`, `rows` by model and key; editable by hand, re-read when changed); fixed user `00000000-0000-4000-8000-000000000001`.
- A pull/action the account cannot afford is often stopped by the client before any request (no server log line).
- `--reset-fixed-user` only when the fixed user's starting data (`seed.py`, `rules/fixed-user.toml`) must change; it wipes pulls and progress. Say whether it is needed.

## Pitfalls

- `hatch check code --fix` (ruff F401 fix; before 2026-11-18 `hatch fmt`) deletes imports used only for side effects (happened with `money`, 2026-11-15). Modules imported only to register actions go into `server.ACTION_MODULES`; that counts as a use for ruff and basedpyright.
- `hatch check code|fmt` (hatch 1.18, replaces the deprecated `hatch fmt`, user's request 2026-11-18) run in their own envs `hatch-check-code` and `hatch-check-fmt`, configured in `offline-server/hatch.toml` (ruff 0.17.5, `config-path = "none"` so ruff reads `ruff.toml`). Without that config they use hatch's default ruff and rules (happened 2026-11-15). Do not run `hatch check` without a subcommand or `hatch check types`: `hatch-check-types` is not configured (default: pyrefly, pytest; downloads). Type check stays `hatch run basedpyright`.
- `hatch run python -c "..."` mangles `{...}` (hatch context fields): write a script file.
- Bash heredocs with apostrophes inside a quoted `-c` or nested quotes break; Python with `\\u`, `\n` in heredocs gets mangled: write a script file with the Write tool.
- PowerShell `Cert:` drive does not exist when `powershell.exe` is started from Git Bash: use the PowerShell tool.
- mitmproxy local mode: `flow.request.host` is the IP; the name is `pretty_host`. mitmproxy has a built-in addon called `export`: do not name a class `Export`.
- The mitmproxy CA stays in the user Root store (user's decision); captures still need the user's OK each time.
- Contributor-guide rule (remove the CA) is for other people's PCs, not this one.
- Real server answers leave out empty fields (deck slots) and bonus lists that are not due (`loginBonusList`): send fields the client tests for presence only when they have content.

## Open technical questions

In the register [Open issues](../project/92-issues.md), with permanent numbers (`I-n`). Never renumber or reuse a number; a settled issue moves to its Closed table with date and outcome; a new one gets the next free number.

Settled offline (2026-11-12, [Events, quests and battle data](../server/34-events-and-quests.md)): player skills local, enemy skills only from `battle/start`; no story text from the server (935 scenes local); 42 of 47 old expedition ids map to story events; quest definitions in `work/offline/quests/` (4,902).

## Keeping docs current

- When work pauses or a step finishes: update this page (current state, next), `docs/project/90-log.md`, the spec page.
- When status or plans change for the user: `00-progress.md` (plain language, no implementation detail).
- New page: in the folder of its section (`introduction/` (status, commands, contributor guide), `game/`, `server/`, `tooling/`, `agents/`, `project/`), then `docs/SUMMARY.md` + `docs/README.md` table, then `mdbook build`. Never run `mdbook build` with a `SUMMARY.md` that names missing files: mdBook creates empty placeholders for them (happened 2026-11-15); server pages: `offline-server/docs/README.md` + `docs/server/40-server-docs.md` (not in the book).
- "Open issues" from the user = `docs/project/92-issues.md`, as tables grouped into sections, always with the `I-n` numbers. Keep it current: add new open items there (next free number), move settled ones to Closed, and keep `00-progress.md` "Waiting on you" and "Later" in step (same numbers).
- `issues/`: server/plugin work as GitHub-ready issue files. Finished work: set `state: closed`, `closed`, `commits`, and say what is not tested in the game yet. New planned server/plugin work: next free `NNN` file, `register: I-n` if it has one.
