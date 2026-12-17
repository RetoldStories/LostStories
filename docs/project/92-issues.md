# Open issues

This page is the register of the project's issues: what waits on you, what is ready, and what is open. Every issue has a permanent ID `I-NNN` (`I-001`, `I-002`, ...), so you can refer to it at any time and it means the same thing every time this list is shown. Each issue is one file in `issues/` at the repository root, ready to become a GitHub issue; this page is the overview, grouped by status, and the files hold the details.

How the IDs work:

- The number is the file number in `issues/` (`040-gacha-animation-crash.md` is `I-040`) and is never changed or reused. A new issue gets the next free number and its file in the same commit.
- A settled issue keeps its number and moves to [Closed](#closed) with its date and outcome.
- An issue moves between sections as its status changes (the header field `status` in its file).
- Until 2026-11-19 the register had its own numbers (`I-1` to `I-35`). They are kept in each file as `old-id`, and the [mapping table](#old-numbers) at the end translates them; old commit messages and the project log use them.

The types, labels, milestones and project statuses, and how they map to GitHub, are described in `issues/README.md`. In short:

- **Type:** Feature, Bug, Task, Question, Capture (needs captured game data) or Decision (waits on you).
- **Labels:** `component:` (offline-server, game-client, plugin, tooling, docs, build), `area:` (gacha, battles, training, quests, expeditions, exchange, translation, security) and `state:human-work` (done by people, not the agent; see [Work for humans](93-human-work.md)).
- **Milestones:** Playable offline, First public release, Translation.

The sections below are the project statuses. The register of 2026-11-19 closes I-050 and I-051 for the agent (handed to humans) while their files stay open for people.

## Waiting on you

Decisions only you can make.

| ID | Type | Issue | Milestone | Labels |
|---|---|---|---|---|
| I-036 | Decision | [Decide where BepInEx and XUnity are installed](../../issues/036-bepinex-in-game-folder.md) (sub-issue of I-028) | Translation | `component:plugin`, `area:translation` |

## Ready

Work that can start now.

| ID | Type | Issue | Milestone | Labels |
|---|---|---|---|---|
| I-029 | Feature | [Build a start program for the game with its plugins](../../issues/029-plugin-start-program.md) (sub-issue of I-028) | First public release | `component:plugin`, `area:translation`, `component:game-client` |
| I-030 | Task | [Test the untested features in the game](../../issues/030-in-game-tests.md) | Playable offline | `component:offline-server`, `area:gacha`, `area:training`, `area:quests` |
| I-032 | Feature | [Make the local CA safe for players' PCs](../../issues/032-local-ca-security.md) (priority High) | First public release | `area:security`, `component:offline-server`, `component:plugin` |
| I-040 | Bug | [Find the gacha piece animation crash](../../issues/040-gacha-animation-crash.md) | Playable offline | `area:gacha`, `component:game-client`, `component:offline-server` |

## Waiting for data

Needs captured game data or a capture from real play; nothing happens without it.

| ID | Type | Issue | Milestone | Labels |
|---|---|---|---|---|
| I-022 | Feature | [Add account creation and the tutorial](../../issues/022-tutorial.md) | Playable offline | `component:offline-server` |
| I-034 | Capture | [Battle data for quests without a capture](../../issues/034-battle-data-gaps.md) | Playable offline | `area:battles`, `component:offline-server` |
| I-037 | Capture | [Check the first-clear LIMIT_BREAK_RANK_3 reward](../../issues/037-first-clear-rank-reward.md) (sub-issue of I-034) |  | `area:battles`, `component:offline-server` |
| I-038 | Capture | [Settle the training room bonus and odds](../../issues/038-training-room-bonus.md) |  | `area:training`, `component:offline-server` |
| I-039 | Capture | [Capture the rates of the other banner types](../../issues/039-gacha-banner-rates.md) |  | `area:gacha`, `component:offline-server` |
| I-041 | Capture | [Capture the real exchange and present box answers](../../issues/041-exchange-present-box-answers.md) |  | `area:exchange`, `component:offline-server` |
| I-042 | Capture | [Find the story events of five expedition ids](../../issues/042-expedition-story-events.md) |  | `area:expeditions`, `component:offline-server` |
| I-050 | Capture | [Capture battle drop rates](../../issues/050-battle-drop-rates.md) (sub-issue of I-034) |  | `area:battles`, `state:human-work` |
| I-051 | Capture | [Capture the enemy skills of quests](../../issues/051-battle-enemy-skills.md) (sub-issue of I-034) |  | `area:battles`, `state:human-work` |
| I-056 | Capture | [Verify the weakened retry's charge](../../issues/056-verify-weakened-retry.md) |  | `area:battles`, `component:offline-server` |

## On hold

Shelved or paused on your decision, among them the translation work.

| ID | Type | Issue | Milestone | Labels |
|---|---|---|---|---|
| I-028 | Feature | [Add a translation plugin](../../issues/028-translation-plugin.md) | Translation | `component:plugin`, `area:translation` |
| I-044 | Question | [Check whether a server reacts to a modded client](../../issues/044-modded-client-reaction.md) (sub-issue of I-028) | Translation | `area:translation`, `component:plugin` |
| I-045 | Question | [Check that translated lines fit the game's text boxes](../../issues/045-translated-lines-fit.md) (sub-issue of I-028) | Translation | `area:translation`, `state:human-work` |
| I-046 | Question | [Watch the older System and mscorlib code paths](../../issues/046-system-mscorlib-paths.md) (sub-issue of I-028) | Translation | `component:plugin` |
| I-047 | Task | [Check the videos and voice lines for translation context](../../issues/047-translation-aids.md) (sub-issue of I-028) | Translation | `area:translation`, `state:human-work` |
| I-049 | Feature | [Serve all game files from the server's own data](../../issues/049-serve-all-game-files.md) |  | `component:offline-server`, `component:build` |
| I-072 | Bug | [Let testers build the server's data without recordings](../../issues/072-testers-bootstrap.md) | First public release | `component:build`, `component:docs` |

## Backlog

Planned for later.

| ID | Type | Issue | Milestone | Labels |
|---|---|---|---|---|
| I-025 | Feature | [Redirect the game's chat connection](../../issues/025-chat-redirect.md) |  | `component:offline-server`, `component:plugin`, `component:game-client` |
| I-026 | Feature | [Run the web app's clock on Japan time](../../issues/026-web-clock.md) |  | `component:offline-server`, `component:game-client` |
| I-027 | Feature | [Allow rules as CSV](../../issues/027-rules-csv.md) |  | `component:offline-server` |
| I-057 | Feature | [Let the player build their account in an interactive setup](../../issues/057-account-setup-wizard.md) (sub-issue of I-058) |  | `component:offline-server` |
| I-064 | Task | [Package the plugin install for players' PCs](../../issues/064-package-the-plugin-install.md) | First public release | `component:plugin`, `component:tooling`, `area:security` |
| I-065 | Task | [Test the README on an everyday PC](../../issues/065-test-the-readme-on-a-pc.md) | First public release | `component:docs` |
| I-071 | Feature | [Add the guild](../../issues/071-guild.md) | Playable offline | `component:offline-server` |

## Closed

| ID | Type | Issue | Closed | Outcome |
|---|---|---|---|---|
| I-001 | Feature | [Add a stand-in web server for the game](../../issues/001-stand-in-server.md) | 2026-11-08 |  |
| I-002 | Task | [Build the server with hatch, uv and ruff](../../issues/002-build-setup.md) | 2026-11-13 |  |
| I-003 | Feature | [Add login, HTTPS and a TOML config](../../issues/003-login-https-config.md) | 2026-11-13 |  |
| I-004 | Feature | [Log to the console and a rotating file](../../issues/004-logging.md) | 2026-11-13 |  |
| I-005 | Feature | [Add a BepInEx plugin that redirects the game](../../issues/005-redirect-plugin.md) | 2026-11-13 |  |
| I-006 | Feature | [Forward the game's log to the server](../../issues/006-game-log.md) | 2026-11-14 |  |
| I-007 | Task | [Add a generic helper for game actions](../../issues/007-action-helper.md) | 2026-11-15 |  |
| I-008 | Feature | [Serve a fixed user with minimal data](../../issues/008-fixed-user.md) | 2026-11-15 |  |
| I-009 | Feature | [Make the main menu and profile work](../../issues/009-menu-profile.md) | 2026-11-15 |  |
| I-010 | Feature | [Add training](../../issues/010-training.md) | 2026-11-15 |  |
| I-011 | Feature | [Add the gacha](../../issues/011-gacha.md) | 2026-11-16 | Fixed: our 10-pull shuffles (`184d910`); not tested in the game yet |
| I-012 | Feature | [Add the gacha exchange](../../issues/012-gacha-exchange.md) | 2026-11-15 |  |
| I-013 | Feature | [Add the present box](../../issues/013-present-box.md) | 2026-11-15 |  |
| I-014 | Feature | [Answer money/init](../../issues/014-money-init.md) | 2026-11-15 |  |
| I-015 | Feature | [Add deck formation](../../issues/015-decks.md) | 2026-11-15 |  |
| I-016 | Task | [Type the server strictly](../../issues/016-strict-types.md) | 2026-11-16 |  |
| I-017 | Bug | [Answer in Japan time](../../issues/017-japan-time.md) | 2026-11-16 |  |
| I-018 | Feature | [Refill stamina](../../issues/018-stamina.md) | 2026-11-16 | Minutes: the in-game help says 1 per 6 minutes, and you confirmed it. Also recorded: pizza +50 / +100, Sakuradite refill (100, 30 a day, full but at least 100), refunds on retire, no refill above the maximum ([Actions](../../server/docs/33-actions.md#quests-and-battles-as-captured-2026-11-14-to-16)). Built in our server the same day (`stamina.py`), with the server's times in Japan time |
| I-019 | Task | [Store accounts as JSON files](../../issues/019-json-accounts.md) | 2026-11-16 |  |
| I-020 | Feature | [Move game rules into editable files](../../issues/020-rules-overlay.md) | 2026-11-17 | Done: default rules as TOML, one file per topic, in `server/rules/` (gacha, training, stamina, fixed user), no defaults in the code. Changes go into the server's database (`[database]`, default `data/`, ignored by git), which holds only what differs from the defaults: changed rule values, changed pilots and KMFs, and the accounts. Read again when changed; not tested in the game yet. CSV for large tables noted as I-027 |
| I-021 | Feature | [Add quests](../../issues/021-quests.md) | 2026-11-17 |  |
| I-023 | Feature | [Add the gacha history](../../issues/023-gacha-history.md) | 2026-11-19 | Every pull is kept (newest 100 by default, up to 1000), listed by `GachaHistory` and replayed by `gacha/result/<id>`; not tried in the game yet. The newer banner list and daily pull became I-055 |
| I-024 | Feature | [Add a bonus KMF for Kallen on test banner 9001](../../issues/024-kallen-bonus-kmf.md) | 2026-11-18 | Done, your decision: she brings her ボールス (Bors, KMF 2820), set in the new `bonus_kmfs` rule; not tested in the game yet [Gacha](../../server/docs/43-gacha.md) |
| I-031 | Feature | [Add battles](../../issues/031-battles.md) | 2026-11-18 | Built, your decisions: only quests with a captured battle (I-034), the deck's battle data built from the master lists, drops one enemy in three, main story only. `battle/start`, `battle/end`, `battle/skip` pay drops, stamina, experience and clear rewards; not tested in the game yet [Battles](../../server/docs/47-battles.md) |
| I-033 | Feature | [Give the server its own command line](../../issues/033-server-cli.md) | 2026-11-18 |  |
| I-035 | Decision | [Decide how contributors send in their data](../../issues/035-contributor-delivery.md) | 2026-12-06 | Decided: contributors upload `send-me.zip` to a file hoster and send the maintainer the link |
| I-043 | Feature | [Add the weakened retry of a lost battle](../../issues/043-battle-retry.md) | 2026-11-19 | `battle/start` sends `retryWeakenedData`; `battle/end` with `isRetryWeakened` takes one retry item or else 50 Sakuradite, once (a guess, verified by I-056); not tried in the game yet |
| I-052 | Task | [Apply the game patch of 2026-11-16](../../issues/052-game-patch-2026-11-16.md) | 2026-11-18 |  |
| I-053 | Task | [Refresh the web endpoint tables](../../issues/053-endpoint-tables.md) | 2026-11-19 |  |
| I-054 | Task | [Keep the issues as files for GitHub](../../issues/054-issues-as-files.md) | 2026-11-17 |  |
| I-060 | Feature | [Add the in-game shop](../../issues/060-shop.md) | 2026-12-03 | `ShopTop` and `shop/buy` work and match the 35 captured purchases; pilots, KMFs and costumes wait in the present box, BGM is an item; not tried in the game yet [Shop](../../server/docs/48-shop.md) |
| I-055 | Feature | [Add the newer banner list and the free daily pull](../../issues/055-gacha-banner-list-daily.md) | 2026-12-02 | The daily pull (banner 1001, resets 00:00 JST) and the free event 10-pull of banner 1804 (one stock pull a day, 20 in all) work; not tried in the game yet [Gacha](../../server/docs/43-gacha.md) |
| I-062 | Feature | [Add daily quests](../../issues/062-daily-quests.md) | 2026-11-28 | Built, your decisions: the limit per type resets at 0:00 Japan time, extra clears cost 25 Sakuradite, the bonus weekday doubles every drop, drops measured from the captures; 26 of 30 quests have battle data (`515001` to `515003`, `516002` missing, I-034); not tried in the game yet ([Battles](../../server/docs/47-battles.md)) |
| I-063 | Feature | [Add the daily login bonus](../../issues/063-login-bonus.md) | 2026-11-28 | Built, your decisions: rewards straight to the account, only days with a login count, weeks change Monday 0:00 Japan time, patterns `A1` to `A4` in turn (the order after `A2` is a guess); comeback, start dash, campaign, lottery and birthday bonuses not built; not tried in the game yet ([Login bonus](../../server/docs/49-login-bonus.md)) |
| I-048 | Task | [Prepare the repository for GitHub](../../issues/048-prepare-github-repository.md) | 2026-12-03 | The repository is public; board, token and team left out |
| I-066 | Feature | [Add pilot enforcement](../../issues/066-pilot-enforcement.md) | 2026-12-06 | Experience, trust, limit break, feature, revision and the favorite and archive flags work; experience and revision match the capture of 2026-12-06; not tried in the game yet [Pilot enforcement](../../server/docs/50-cards.md) |
| I-059 | Feature | [Add pilot costumes](../../issues/059-pilot-costumes.md) | 2026-12-06 | `card/costume/dressUp` and the costume bookmarks work from the capture of 2026-12-06; not tried in the game yet; how a player gets arena medals for the costume shop is still open [Pilot enforcement](../../server/docs/50-cards.md#rocket-conversion-and-costumes-verified) |
| I-058 | Feature | [Move the server's command line to Rust with clap and inquire](../../issues/058-rust-server-cli.md) | 2026-12-17 | Superseded: the data building moves to `cgls` in Python (2026-12-08) and the Manager is built anew in its own repository; the Rust port of the steps stays as a reference |
| I-067 | Feature | [Add the KMF actions](../../issues/067-knightmare-frame-actions.md) | 2026-12-17 | Carry in and out, dismantle, development, colour, flags and the weapon actions work; not tried in the game yet. Leftovers (unverified skip price, receive rows and disassemble rate, the archive action) go to the new Server repository [KMF](../../server/docs/54-kmf.md) |
| I-068 | Feature | [Add the profile and account settings actions](../../issues/068-profile-settings.md) | 2026-12-17 | 12 of the 14 `gameUser` actions work, from the web app code (no recording); not tried in the game yet. `review/reject` left out, `initialize` belongs to I-022 [Profile settings](../../server/docs/52-profile.md) |
| I-069 | Feature | [Add expeditions](../../issues/069-expeditions.md) | 2026-12-17 | Start, return, skip, skip all and the stage battles work for the permanent areas 183 to 188; not tried in the game yet. Event areas and the rest go to the new Server repository [Expeditions](../../server/docs/53-expeditions.md) |
| I-070 | Feature | [Add the missions and their rewards](../../issues/070-missions.md) | 2026-12-17 | The mission lists and their rewards work, counted for pilots, KMFs, quests, chapters, battles, gacha and the menu pilot; not tried in the game yet. Guild, arena and account-link missions go to the new Server repository [Missions](../../server/docs/51-missions.md) |

## Old numbers

| Old | New |
|---|---|
| I-1 | I-052 |
| I-2 | I-022 |
| I-3 | I-035 |
| I-4 | I-036 |
| I-5 | I-024 |
| I-6 | I-031 |
| I-7 | I-053 |
| I-8 | I-011 |
| I-9 | I-050 |
| I-10 | I-051 |
| I-11 | I-037 |
| I-12 | I-018 |
| I-13 | I-038 |
| I-14 | I-039 |
| I-15 | I-040 |
| I-16 | I-023 |
| I-17 | I-041 |
| I-18 | I-042 |
| I-19 | I-029 |
| I-20 | I-028 |
| I-21 | I-044 |
| I-22 | I-045 |
| I-23 | I-046 |
| I-24 | I-025 |
| I-25 | I-047 |
| I-26 | I-026 |
| I-27 | I-020 |
| I-28 | I-048 |
| I-29 | I-054 |
| I-30 | I-027 |
| I-31 | I-049 |
| I-32 | I-032 |
| I-34 | I-034 |
| I-35 | I-043 |

I-6 was split into the quests (I-021) and the battles (I-031); the register's I-6 means I-031. I-16 was split into the history (I-023, done) and the banner list with the daily pull (I-055).
