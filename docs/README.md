# Code Geass: Lost Stories – Analysis Notes

Notes on the PC (DMM) version of Code Geass: Lost Stories (ロススト): how the game is built, how its text could be translated, and how a local server could replace the game's server.

**Where to start:** people read [Status and next steps](introduction/00-progress.md); AI agents read [Agent handoff](agents/03-agent-handoff.md). The rest of the book is written for people; pages written for agents say so at the top.

## Quick facts

- Install folder `D:\Games\codegeass` (575 MB). The game downloads about 27 GB more into `C:\Users\<user>\AppData\LocalLow\`.
- Unity 2021.3.45f2 with the Mono backend, so the game code is ordinary .NET and decompiles cleanly.
- Asset bundles are not encrypted. Audio and video are, and the key is known.
- Story text is plain JSON (2.84 million characters). The menus are a web app that gets its data from the server.

## Pages

| Page | Content |
|---|---|
| **Introduction** | |
| [Capturing game data](introduction/60-capturing-for-contributors.md) | For contributors: record the game's traffic while playing, clean it of personal data, send it in |
| [Status and next steps](introduction/00-progress.md) | **Start here.** Where the project stands, next steps, what waits on you, decisions |
| [Commands](introduction/01-commands.md) | The commands used most: run the server, a VM test session, CLI, plugin build, the book |
| **Game and translation** | |
| [Game data](game/10-game-layout.md) | Where the data lives, bundles and catalogs, updates, stale and missing files |
| [Audio and video](game/11-audio-and-video.md) | The key, decoding (not needed, low priority), the voice batch |
| [Game code](game/12-game-code.md) | What the decompiled code holds, server address, anti-cheat, debug code |
| [Battle system](game/13-battle-system.md) | Fight flow, damage formula, skills (affectors), AI |
| [Story engine and scenes](game/14-story-engine.md) | Story commands, text fields, presentation, scene commands |
| [Translation plan](game/20-translation-plan.md) | Decisions, where all the text is, caption lines, code strings, fonts |
| [Story text](game/21-story-text.md) | Volume, format, an example episode, the two routes into the game |
| [Menus and master data](game/22-menus-and-master-data.md) | The web app and the data the server sends |
| [Loading into the game](game/23-loading-into-the-game.md) | BepInEx and our plugins, optional XUnity (BepInEx only in the test VM) |
| [Text baked into images](game/24-text-in-images.md) | Web images and Unity textures with Japanese text |
| **Server** | |
| [Events, quests and battle data](server/34-events-and-quests.md) | Old and running events, local quest definitions, event maps, what a battle needs |
| [Web files and request log](server/36-web-files-and-requests.md) | Where the web files came from, every request sent to the server, the traffic capture |
| [Server documentation](server/40-server-docs.md) | Pointer: the server's specification and design live outside this book, in `offline-server/docs/` |
| [Testing in a Hyper-V VM](server/42-testing-in-a-vm.md) | Run a copy of the game in an isolated VM against our server, both routes, tooling |
| **Tooling** | |
| [Tools](tooling/50-tools.md) | Installed and chosen tools, candidates, what exists online |
| [Our CLI and scripts](tooling/51-cli.md) | Our own tooling and what each part does |
| [BepInEx and our plugin](tooling/53-our-bepinex-plugin.md) | How BepInEx and Harmony get our code into the game; our plugin: server redirect, log forwarding, settings, build, the game's stripped core libraries |
| **For AI agents** | |
| [Agent handoff](agents/03-agent-handoff.md) | **Agents start here.** Current technical state, how to build and test a screen, pitfalls, open technical questions |
| [Tooling reference](agents/02-tooling-reference.md) | Paths, commands and facts |
| **Project** | |
| [Project log](project/90-log.md) | Dated history |
| [Backup and private data](project/91-backup-and-privacy.md) | The backups, how to restore, what must not be shared |

## Building

The sources are in `docs/`, one folder per section (`introduction/`, `game/`, `server/`, `tooling/`, `agents/`, `project/`); this page and `SUMMARY.md` stay at the top. From `<repo>`: `mdbook build` (output in `book/`) or `mdbook serve --open` for a live preview.
