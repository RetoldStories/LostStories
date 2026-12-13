# Code Geass: Lost Stories – Analysis Notes

Notes on the PC version of Code Geass: Lost Stories (ロススト): how the game is built, how its text could be translated, and how a local server can replace the game's server.

**Where to start:** people read [Status and next steps](introduction/00-progress.md); AI agents read [Agent handoff](agents/03-agent-handoff.md). Everything else is written for people; the two pages written for agents say so at the top.

## Quick facts

- The install folder `D:\Games\codegeass` has 575 MB. The game downloads about 27 GB more into `C:\Users\<user>\AppData\LocalLow\`.
- The game is Unity 2021.3.45f2 with the Mono backend, so its code is ordinary .NET and decompiles cleanly.
- Asset bundles are not encrypted. Audio and video are, and the key is known.
- The story text is plain JSON (2.84 million characters). The menus are a web app that gets its data from the server.
- Our own server already runs the game's main menu, profile, training, gacha, exchange, present box and decks (in a test VM).

## What is in this book

**Introduction.** Besides this page:

- [Capturing game data](introduction/60-capturing-for-contributors.md): for contributors. How to record the game's traffic while playing, clean it of personal data, and send it in.
- [Sharing game data](introduction/61-sharing-game-data.md): for contributors. How to find the game files and game data we lack in your own game and pack them, without personal data.
- [Status and next steps](introduction/00-progress.md): where the project stands, what comes next, what waits on you, and the decisions so far.
- [Commands](introduction/01-commands.md): the commands used most: running the server, a test session in the VM, our command-line tool, building the plugin, building this book.
- [Project layout](introduction/02-project-layout.md): the folders of the repository, what belongs where, and how to run each part from the root.

**Game and translation.** How the game is built and where its text is:

- [Game data](game/10-game-layout.md): where the data lives, bundles and catalogs, audio and video and their key, game updates, and what is missing.
- [Game code](game/12-game-code.md): what the decompiled code holds: the server address, anti-cheat, debug code.
- [Battle system](game/13-battle-system.md): how a fight runs, the damage formula, skills and AI.
- [Story engine and scenes](game/14-story-engine.md): story commands, how text is shown, scene commands.
- [Translation](game/20-translation.md): the plan, where all the text is, the story text and its format, the two routes into the game, the menu text, text baked into images, and fonts.

**Server.** What the game expects from its server, and our replacement:

- [Server documentation](server/40-server-docs.md): a pointer. The server's specification and design live with its source, in `server/docs/`.
- [The web app](server/36-web-app.md): how the menus get their data, our copies of the web app, every request we sent to the real server, and the captures of real play.
- [Events, quests and battle data](server/34-events-and-quests.md): old and running events, the local quest definitions, event maps, and what a battle needs from the server.
- [Testing in a Hyper-V VM](server/42-testing-in-a-vm.md): running a copy of the game in an isolated VM against our server.

**Tooling.**

- [Tools](tooling/50-tools.md): the tools we installed or chose, candidates, and what already exists for this game.
- [Our CLI and scripts](tooling/51-cli.md): our own command-line tool `cgls` and what each command does.
- [BepInEx and our plugins](tooling/53-bepinex.md): how BepInEx and Harmony get our code into the game, our server redirect plugin, the game's stripped core libraries, and the optional XUnity.
- [The data folder](tooling/54-data-folder.md): the project's data outside the repository, grouped by role (sources, build, research, server, outbox, backup, downloads), what each folder holds, which command makes it, and the old `local/` paths.
- [Plugin development notes](tooling/55-plugin-development.md): plugin or preloader patcher, our redirect compared with another group's storage relocator, and the proposed layout of one project per feature.

**For AI agents.** Terse pages for Claude and other agents:

- [Agent handoff](agents/03-agent-handoff.md): the current technical state, how a screen is built and tested, pitfalls, and open technical questions.
- [Tooling reference](agents/02-tooling-reference.md): paths, commands and facts.

**Project.**

- [Project log](project/90-log.md): the dated history.
- [Backup and private data](project/91-backup-and-privacy.md): the backups, how to restore them, and what must not be shared.
- [Open issues](project/92-issues.md): every issue, grouped by status, with a permanent ID (`I-001`, `I-002`, ...); one file per issue in `issues/`.
- [Work for humans](project/93-human-work.md): translation, collecting game data and battle details, which people do and the agent does not.
- [Captures still needed](project/94-captures-needed.md): the open issues that wait for captured game data, and what each needs.
- [Missing battles](project/95-missing-battles.md): the quests without battle data, by type and chapter.
- [Repository split](project/96-repository-split.md): the plan to split this repository into six (Legacy, Manager, Server, Common, Plugins and Docs), with the decisions made and still open.

## Building this book

The sources are in `docs/`, one folder per section (`introduction/`, `game/`, `server/`, `tooling/`, `agents/`, `project/`); this page and `SUMMARY.md` stay at the top. From `<repo>`, run `mdbook build` (the output goes to `book/`) or `mdbook serve --open` for a live preview.
