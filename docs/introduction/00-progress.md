# Status and next steps

- **The game runs against our own server**, in a test VM: it starts, logs in, and reaches the main menu with a ready-made test account (the "fixed user").
- **Working in the game:** the main menu, the profile, training, the gacha (with the real rates), the gacha exchange, the present box and deck formation.
- **Battles are built** (2026-11-18, not tried in the game yet), but only for the quests whose battle we captured: 985 so far (2026-12-06), among them 863 main story quests, all 30 daily quests and the ten stages of one expedition area. **Daily quests are built too** (2026-11-28, not tried in the game yet): the daily limit per type, extra clears for 25 Sakuradite and the double-drop bonus day. **The daily login bonus is built too** (2026-11-28, not tried in the game yet): the first menu page of a day pays the weekly reward and the total milestones. The last four daily quests were captured on 2026-11-29. The drop boost item turned out not to stack with the bonus weekday; our server is fixed accordingly.
- **Pilot enforcement is built** (2026-12-06, I-066, not tried in the game yet): experience, trust, limit break, features, revision and the favorite flag, with your capture of levelling replayed as a test. **Still missing as actions** (the server answers them with nothing): the KMF screens (I-067), the profile settings (I-068, only the favorite pilot and the menu pilot are built), expeditions (I-069), and the arena and guilds.
- **Missions are built for the pilot upgrades** (2026-12-06, I-070, not tried in the game yet): the mission screen shows the permanent and the beginner missions, pilot upgrades count toward them, and the rewards can be received. Missions about quests, KMFs, gacha pulls, the guild and the arena are listed but do not count yet, and the daily and weekly missions are missing.
- **Expeditions are built** (2026-12-06, I-069, not tried in the game yet): the permanent areas 183 to 188, sending an area out (one sortie a day), the ten stage battles of area 188 with the pilots' HP carrying over and the stage rewards, skipping a cleared area, and coming back without a clear. Start, skip and the battles follow a recording of a contributor; returning (a retire that resets the run) and "skip all" (pays the stages still left) follow a contributor's description. Missing: the event expedition areas and the 300 areas without a captured definition. At the same time the quest data was repaired: 48 quests had taken the battle's copy of themselves instead of their own data.
- **Built 2026-11-19 (not tried in the game yet):** the gacha history screen and the weakened retry after a lost battle.
- **Daily quests, daily login bonus and the plugin-only redirect are on the main branch** (2026-12-03, I-062, I-063), together with the free gacha pulls of I-055 (only one of two versions kept). None of it has been tried in the game yet. The README, a license (MIT) and a contributing guide exist; players cannot finish the plugin install yet (I-064).
- **Project folders reorganised (2026-11-30, on a branch, not merged):** the server, the tools and the plugins each have their own folder and everything runs from the repository root ([Project layout](02-project-layout.md)).
- **Planned:** the server's command line moves to Rust, with an interactive setup for rebuilding your account (I-058, I-057).
- **The gacha's free pulls are built** (2026-11-28, I-055, not tried in the game yet): the free 10-pull of banner 1804 (one per day, unused days are kept) and the free daily pull of the standard banner.
- **Next:** testing quests and battles in the VM, then the remaining screens. New accounts and the tutorial come last.
- **Translation is on hold** (your decision).

The full history is in the [Project log](../project/90-log.md), and the commands are on [Commands](01-commands.md).

## Where we stand

**The game itself is mapped.** We know where all its data lives and what it contains ([Game data](../game/10-game-layout.md)); nothing needed is missing, and nothing is encrypted in a way that matters. The audio and video key is known, though decoding them is not needed, since the game plays its original files (all voices were decoded anyway). The update of 2026-11-12 was checked: content only, no code change. The game code is decompiled and mapped, including the battle system, the story engine, scenes and debug code ([Game code](../game/12-game-code.md)).

**The translation groundwork is done but paused.** The story text is extracted (110,073 unique strings), and all the other places with text are counted: the menus, captions, code strings and text in images ([Translation](../game/20-translation.md)). BepInEx, the loader the translation plugin will use, already runs in the test VM's game copy ([BepInEx and our plugins](../tooling/53-bepinex.md)), but the translation plugin itself is not started.

**The real server is understood well enough to replace it.** What the game expects was read from its code, from the web app (complete locally, with a snapshot of the master data) and from four captures of real play ([Server documentation](../server/40-server-docs.md), [The web app](../server/36-web-app.md)).

**Our server is growing screen by screen.** It handles the boot, login, page data and the game's own log. In the test VM ([Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md)) the main menu, profile, training, gacha, exchange, present box and decks work. Its game rules (gacha rates, training odds, stamina, the test account's starting data) have defaults in the repository; your changes to them, and to single pilots and KMFs, go into the server's own data folder, which also holds the accounts and stays out of git. Changes are picked up while it runs (2026-11-17). The quest screens work without battles (2026-11-17, not tried in the game yet): the main story opens step by step as in the real game, and story episodes can be watched; the test account starts with the story cleared up to a point you choose in its rules. Battles work too (2026-11-18, not tried in the game yet): starting, finishing and skipping a battle, with drops, stamina, experience and the first-clear rewards. The deck's side of a battle is built from the game's own lists and matches the real server's in our captures. The enemy waves, though, only come from the real server, so only quests whose battle we captured can be played: today 985 quests (863 of the main story, the daily quests, three events and one expedition area); the others wait for more captures (I-034). Not built yet: battles of the other quests, most other screens, and new accounts with the tutorial. The server and plugin work, done and planned, is also written up as issue files in `issues/`, ready for GitHub (2026-11-17).

**Other players can share what we lack** (2026-11-17, not yet used by anyone): one program, run with the free tool uv, finds the game files and the game data in their game's web cache (quests, story chapters, game lists, web pages) that we do not have, and packs only those into one file, never their account data ([Sharing game data](61-sharing-game-data.md)). Since 2026-11-21 the package's instructions also explain, step by step, how to record battles and other actions with mitmproxy (administrator rights needed, certificate removed afterwards); the wish list of recordings was refreshed. A guided PowerShell script, `setup.ps1`, now installs uv, can set up recording and runs the program, asking before every step (tested as a dry run only; real runs are still to do). We merge what they send with one command, without duplicates. How they send it to you is still open (I-035).

**The game files are backed up** (2026-12-05, the last day before the server shutdown): one complete backup of 25 GiB in seven parts, without private web view data, tested and restored once into a scratch folder. It replaces the older backups as the copy of the game content and is meant to be handed out together with the offline server and the plugin. Players must start the game only as described here afterwards: a final update expected on 2026-12-06 would replace the program ([Backup and private data](../project/91-backup-and-privacy.md#complete-backup-of-2026-12-05-the-one-to-hand-out)).

## Next steps

1. **Testing quests and battles in the VM.** The test account would need to start late in the story (its rules) to reach the playable main story battles (the daily quests need no story progress).
2. **More battles** (I-034): every captured battle makes one more quest playable. Your web cache keeps only the screens, not the battles, so each needs a traffic capture with your OK.
3. **The remaining menu screens**, one by one: shop, missions, expedition, arena and so on. Captures of their actions help.
4. **New accounts and the tutorial**, last (your decision). They need a capture of a fresh tutorial.
5. **Translation** of story and events, once you give the go-ahead.

## Waiting on you

- **I-035: where contributors send the link.** Decided 2026-11-29: they upload `send-me.zip` to a file hoster of their choice (for example MEGA or MediaFire) and send the download link. Still open: the channel the link goes to (the guides say "the maintainer").
- **I-036: whether to install BepInEx and XUnity in this PC's game folder.** So far they are only in the VM copy.

## Later

- **I-058, the command line in Rust** (ready, not started): the server's command line, not the server, moves to Rust with `clap` and `inquire` soon. **I-057** builds on it: at the first start, an interactive setup lets you rebuild your existing account (Sakuradite, gold, pilots and KMFs, story progress) or start fresh. Its open questions stay open for now.
- **I-059, pilot costumes** (built 2026-12-06, not tried in the game yet): changing a pilot's costume and bookmarking costumes; how an offline player gets the arena medals for the costume shop is still open. **I-060, the in-game shop** (built 2026-12-03, not tried in the game yet; pilots, KMFs and costumes wait in the present box, BGM is unlocked at once, your test account has 10,000 of each shop medal; see [Shop](../../server/docs/48-shop.md)).
- **I-032, the certificate on players' PCs** (high priority: must be solved before the first public release). Today the game trusts our server through a certificate authority of our own, imported on the PC running the game. That is fine in the test VM, but on a player's PC it would be trusted for every website. It has to be limited or replaced first.
- **I-025, chat:** the game connects chat to a fixed address (`wss://chat.lost-stories.net`). Our server should change that once chat matters.
- **I-026, times outside Japan:** the game shows consistent times only on a device set to Japan time. Our server could patch the web app to fix that.
- **I-048, publishing on GitHub** (closed 2026-12-03, the repository is public at `RetoldStories/LostStories`): the history is rewritten without your name, e-mail and personal paths, and the README, licence (MIT), contributing guide, security policy, issue forms, CI and the protection of `main` are in place. All 64 issues are on GitHub, and the plugin has a first pre-release (`plugin-v0.3.0`). The audio key and the short quotes of game text stay in the docs (your decision, 2026-12-03). The project board was left out (your decision, 2026-12-03).
- **I-027, rules as CSV:** the server's game rules are now TOML files you can edit. Big tables such as drops or enemy values may later be easier as CSV, edited in a spreadsheet.
- **I-049, the server serves all game files** (shelved): our server should one day hold and serve everything the game downloads, from its own data folder, with the database moved there too (text files or SQLite still open).
- **I-047, translation aids** (low priority): check the videos for text burned into the picture, and listen to voice lines for context. Decoding is otherwise not needed.

## Decided

- Translation by a human, offline and local, loaded into the game; no machine translation (2026-11-08). It gets into the game through a BepInEx plugin of our own, not by changing game files (2026-11-12). On hold since then.
- Our server works "the usual way": new account, tutorial, stored in a database (2026-11-09). For testing, a fixed ready-made account comes first; new accounts and the tutorial come last (2026-11-15).
- The English (global) version and its datamine are not used (2026-11-09). Debug files and endpoints are out of scope (2026-11-09).
- Our tools are Python, in one command-line tool, `cgls` (2026-11-13). The server is a Python prototype, to be rewritten in another language later; its documentation lives with it (2026-11-15).
- Traffic captures with mitmproxy, each with your OK; its certificate stays installed on this PC since 2026-11-15.
- No redubbing (2026-11-12).
- Gacha rates the captures lack are taken from the fan site appmedia.jp (2026-11-15).
