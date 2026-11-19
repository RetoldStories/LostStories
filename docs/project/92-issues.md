# Open issues

This page is the register of the project's open issues: decisions that wait on you, work that is ready to start, and questions the data does not answer yet. Every issue has a permanent number (`I-1`, `I-2`, ...), so you can refer to it at any time and it means the same thing every time this list is shown.

How the numbers work:

- A number is never changed and never reused. A new issue gets the next free number, whatever its section.
- A settled issue moves to [Closed](#closed) with its date and outcome; its number stays taken.
- An issue may move between sections (for example from "Waiting on you" to "Ready to do") and keeps its number.

Details live on the linked pages; this page holds the numbers and a one-line summary.

This register covers the whole project, findings and decisions included. The server and plugin work, done and planned, is also kept as one file per issue in `issues/` at the repository root, ready to become GitHub issues; each of those files names its register entry, if it has one. When work starts or finishes, keep both in step (I-29, 2026-11-17).

## Waiting on you

| No. | Issue | Details |
|---|---|---|
| I-3 | **Contributors:** how they send in captures and game files; the guides only say "the maintainer" | [Capturing game data](../introduction/60-capturing-for-contributors.md) |
| I-4 | **BepInEx and XUnity in this PC's game folder,** or only in the VM copy as now | [BepInEx and our plugins](../tooling/53-bepinex.md) |

## Ready to do

Nothing at the moment.

## Open questions

| No. | Area | Question | What would settle it |
|---|---|---|---|
| I-11 | Battles | The first clear's 2 `LIMIT_BREAK_RANK_3`: the reward for all missions? (inferred) | A first clear without all missions |
| I-13 | Training | Room bonus factors in the experience (inferred), GREAT and EXCELLENT odds, the drop rule | Collect with a room bonus of 1 or more; many collects |
| I-14 | Gacha | Rates and steps of pick-up and step-up banners; a new pilot of an unowned character; a new bonus KMF; paid Sakuradite; ticket pulls | Captures |
| I-15 | Gacha | The piece animation's rare client crash (`NullReferenceException`, 1 in 18 before a fix) | Watching a crash: the server log now has one line per pull (2026-11-19), match it with the client's `Player.log` stack trace. Reading the decompiled `PlayAsync` suggests a client timing problem (skip or scene exit while it waits), inferred, not verified |
| I-16 | Gacha | The newer banner list (free event pull 1804, daily pull) and the gacha history: captured, not analysed or built | Build from `work/captures/gacha-rates/` |
| I-17 | Exchange, present box | The real answers and the present comment text | One exchange and one receive, captured |
| I-18 | Expeditions | 5 old expedition ids without a story event | A capture or research |
| I-34 | Battles | **Battle data of quests not captured** (your decision, 2026-11-18: filled in later). The waves and the enemies' battle values come only with `battle/start`; today 5 quests have them (2 main story), so the others are refused | One `battle/start` capture per quest, or a generator from the quest object ([Battles](../../offline-server/docs/47-battles.md)) |
| I-35 | Battles | Continuing a lost battle (`retryWeakenedData`, `isRetryWeakened`): its costs and action; left out of our `battle/start` | A capture of a retry |

## Translation and BepInEx (on hold)

| No. | Question | Details |
|---|---|---|
| I-19 | Does the game start through the DMM launcher with BepInEx, and does DMM or an update notice or remove it? | [BepInEx and our plugins](../tooling/53-bepinex.md#open) |
| I-20 | Do the JSON and web view hooks work? Is the fetched `advfontmaterialdata.bundle` accepted? | [Translation](../game/20-translation.md#open-questions) |
| I-21 | Would the server or DMM react to a modded client? | [Translation](../game/20-translation.md#open-questions) |
| I-22 | Do translated lines fit? Is there text burned into the videos (low priority)? | [Translation](../game/20-translation.md#open-questions) |
| I-23 | Long-term effects of the older `System` and `mscorlib` code paths (none seen so far) | [BepInEx and our plugins](../tooling/53-bepinex.md#open) |

## Later

| No. | Issue | Details |
|---|---|---|
| I-24 | **Chat:** the game connects to a fixed chat address; our server should redirect it once chat matters | [Status](../introduction/00-progress.md#later) |
| I-25 | **Translation aids** (low priority): the videos for burned-in text, the voice lines for context | [Status](../introduction/00-progress.md#later) |
| I-26 | **Times outside Japan:** the client shows some times in the device's zone and assumes Japan time elsewhere, so they disagree unless the device runs on Japan time. Planned (2026-11-16, for later): our server injects a script before `js/system/replacement.js` that runs the web app's clock on Japan time, so all times agree as on a Japanese device; bump the file's version stamp so the web view reloads it. Same injection point as for web text translation (I-20) | [Design and status](../../offline-server/docs/40-our-server.md#status) |
| I-28 | **Prepare the repository for GitHub** (shelved 2026-11-17, your decision). Scan of 2026-11-17: personal paths in `offline-server/server.toml` and about ten docs and VM scripts; "Techpriest" in `book.toml`; only made-up account ids; no secrets. The history has your e-mail in every commit and deleted files not yet reviewed (old conversation and analysis pages, `AGENTS.md`, 26 one-off scripts). The CRIWARE key and quoted game text are in the docs. Your decisions: push the history as is, rewrite it, or start with one fresh commit; the author e-mail; the licence for code and docs; the key and game text (keep, remove, or a private repo). Then a root README with a disclaimer, and the GitHub issues from `issues/` | [Backup and private data](91-backup-and-privacy.md) |
| I-30 | **Rules as CSV** (your note, 2026-11-17): the rules are TOML for now. Large uniform tables may suit CSV better, edited in a spreadsheet: drops (with I-6), enemies (`npcList`), quests, and maybe the pilot and KMF changes, login bonus, gacha exchange, shop and levels. Watch for Excel's semicolons and decimal commas on a German PC | [Design and status](../../offline-server/docs/40-our-server.md#database-and-game-rules) |
| I-31 | **The server serves all game files from its own data** (shelved 2026-11-18, your decision; your goal: duplicate data on the player's PC is fine). Means: one content folder built by `offline-server prepare` (catalogs, file list, `raw_data`, bundles, web app, lists, quests) instead of paths into `work/` and `LocalLow`; contributed game files (`store/game/`) served when they match the file list. Open: whether Unity's cached bundles (`__data`) can be served as they are (unverified); the bundle downloader does not trust our CA ([Boot sequence](../../offline-server/docs/31-boot-sequence.md#certificates)); the server's database then holds all data, text files or SQLite still open (with I-30) | [Our server](../../offline-server/docs/40-our-server.md#database-and-game-rules) |
| I-32 | **High priority, must be solved before the first public release: the local CA on players' PCs** (noted 2026-11-18, your decision). To trust our server, the PC running the game imports our own CA, which is then trusted for every website: whoever has its key could fake any site for that PC. Options: a CA limited to our names, a CA per installation with its key deleted after signing, pinning our certificate in the BepInEx plugin instead of a system-wide CA, and a way to remove it again | [Replacing the server](../../offline-server/docs/30-replacing-the-server.md#the-local-ca-on-other-peoples-pcs-open-i-32) |

## Closed

| No. | Issue | Closed | Outcome |
|---|---|---|---|
| I-10 | **Enemy skills of quests not captured** (only `battle/start` has them) | 2026-11-19 | Handed to humans, your decision: filled in from battle captures that people supply. The agent does not work on it | [Work for humans](93-human-work.md) |
| I-9 | **Battle drop rates:** not sent by the server; meaning of `efficiency` in `questDropLotteryInfoList` | 2026-11-19 | Handed to humans, your decision: settled by many captured runs of one quest, which people do, like translation and I-3. The agent does not work on it; the server keeps its guess (one enemy in three, equal weight) | [Work for humans](93-human-work.md) |
| I-7 | **Web endpoint tables** in `work/offline` | 2026-11-19 | Rerun over the merged web root (`work/webapp/app/web` plus `work/fetched/web`, 180 JS files, fetched last): `endpoints`, `pages`, `models`, `commands` and `page_commands` byte-identical to the tables of 2026-11-09 (211 endpoints, 157 with a caller, 66 pages, 72 models), so the web app code did not change. Only `web_modules.tsv` changed and was replaced: its `in_cache` column checks files next to the JS folder, and the old run had no `css` and `template` folders beside it, so all css and template rows said NO. Now 387 yes, 70 NO (the `test` and debug files not in the app) | [Our CLI and scripts](../tooling/51-cli.md) |
| I-6 | **Battles in our server** | 2026-11-18 | Built, your decisions: only quests with a captured battle (I-34), the deck's battle data built from the master lists, drops one enemy in three, main story only. `battle/start`, `battle/end`, `battle/skip` pay drops, stamina, experience and clear rewards; not tested in the game yet | [Battles](../../offline-server/docs/47-battles.md) |
| I-5 | **A bonus KMF for Kallen** on test banner 9001 | 2026-11-18 | Done, your decision: she brings her ボールス (Bors, KMF 2820), set in the new `bonus_kmfs` rule; not tested in the game yet | [Gacha](../../offline-server/docs/43-gacha.md) |
| I-2 | **Tutorial capture with a new DMM account** | 2026-11-18 | Closed, your decision: not an open decision to discuss here. The tutorial work itself stays planned (issue `022`, last of the next steps) | [Tutorial flow](../../offline-server/docs/41-tutorial-flow.md) |
| I-1 | **Game patch of 2026-11-16** | 2026-11-18 | Applied: no game content changed (all `raw_data` downloaded again, byte-identical; `asset-bundle-hash.csv` only reordered; version still 1.6.11), so no new backup supplement. New game manifest made and the contributor folder rebuilt. Today's web cache copied to `work/webcache-raw/live-2026-11-18` | [Backup](91-backup-and-privacy.md#the-patch-applied-2026-11-18) |
| I-29 | **GitHub issues as files** | 2026-11-17 | Done: 30 files in `issues/` (`NNN-slug.md` with a header: title, state, labels, closed date, commits, register entry). 20 closed issues for the server and plugin work so far, 10 open ones for planned work, among them an in-game test of the features not yet tested. Test VM tooling left out (your decision). Numbered in the order the work happened, so GitHub's numbers match when they are created in that order |
| I-27 | **Game rules as editable files** | 2026-11-17 | Done: default rules as TOML, one file per topic, in `offline-server/rules/` (gacha, training, stamina, fixed user), no defaults in the code. Changes go into the server's database (`[database]`, default `data/`, ignored by git), which holds only what differs from the defaults: changed rule values, changed pilots and KMFs, and the accounts. Read again when changed; not tested in the game yet. CSV for large tables noted as I-30 |
| I-8 | **Gacha 10-pull order:** the real server shuffles the ten cards, ours put the guaranteed one last | 2026-11-16 | Fixed: our 10-pull shuffles (`1a91222`); not tested in the game yet |
| I-12 | **Stamina refill rate:** 1 per `checkPeriod` 6, unit unknown | 2026-11-16 | Minutes: the in-game help says 1 per 6 minutes, and you confirmed it. Also recorded: pizza +50 / +100, Sakuradite refill (100, 30 a day, full but at least 100), refunds on retire, no refill above the maximum ([Actions](../../offline-server/docs/33-actions.md#quests-and-battles-as-captured-2026-11-14-to-16)). Built in our server the same day (`stamina.py`), with the server's times in Japan time |
