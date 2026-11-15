# Code Geass: Lost Stories – Analysis Notes

Notes on the PC (DMM) version of Code Geass: Lost Stories (ロススト): how the game is built, how its text could be translated, and how a local server could replace the game's server.

## Quick facts

- Install folder `D:\Games\codegeass` (575 MB). The game downloads about 27 GB more into `C:\Users\<user>\AppData\LocalLow\`.
- Unity 2021.3.45f2 with the Mono backend, so the game code is ordinary .NET and decompiles cleanly.
- Asset bundles are not encrypted. Audio and video are, and the key is known.
- Story text is plain JSON (2.84 million characters). The menus are a web app that gets its data from the server.

## Pages

| Page | Content |
|---|---|
| [Progress and next steps](00-progress.md) | **Start here.** Status, next steps, open questions, decisions |
| [Commands](01-commands.md) | The commands used most: run the server, a VM test session, CLI, plugin build, the book |
| **Game** | |
| [Game data](10-game-layout.md) | Where the data lives, bundles and catalogs, updates, stale and missing files |
| [Audio and video](11-audio-and-video.md) | The key, decoding (not needed, low priority), the voice batch |
| [Game code](12-game-code.md) | What the decompiled code holds, server address, anti-cheat, debug code |
| [Battle system](13-battle-system.md) | Fight flow, damage formula, skills (affectors), AI |
| [Story engine and scenes](14-story-engine.md) | Story commands, text fields, presentation, scene commands |
| **Translation** | |
| [Translation plan](20-translation-plan.md) | Decisions, where all the text is, caption lines, code strings, fonts |
| [Story text](21-story-text.md) | Volume, format, an example episode, the two routes into the game |
| [Menus and master data](22-menus-and-master-data.md) | The web app and the data the server sends |
| [Loading into the game](23-loading-into-the-game.md) | BepInEx and our plugins, optional XUnity (BepInEx only in the test VM) |
| [Text baked into images](24-text-in-images.md) | Web images and Unity textures with Japanese text |
| **Server** | |
| [Events, quests and battle data](34-events-and-quests.md) | Old and running events, local quest definitions, event maps, what a battle needs |
| [Web files and request log](36-web-files-and-requests.md) | Where the web files came from, every request sent to the server, the traffic capture |
| [Server documentation](40-server-docs.md) | Pointer: the server's specification and design live outside this book, in `offline-server/docs/` |
| [Testing in a Hyper-V VM](42-testing-in-a-vm.md) | Run a copy of the game in an isolated VM against our server, both routes, tooling |
| **Tooling** | |
| [Tools](50-tools.md) | Installed and chosen tools, candidates, what exists online |
| [Our CLI and scripts](51-cli.md) | Our own tooling and what each part does |
| [How BepInEx and Harmony work](52-bepinex-and-harmony.md) | How the loader gets our plugin into the game and how Harmony patches methods in memory |
| [Our BepInEx plugin](53-our-bepinex-plugin.md) | The server redirect and log forwarding: settings, build, and the game's stripped core libraries |
| [Tooling reference](02-tooling-reference.md) | Short paths and commands (for Claude) |
| **Contributing** | |
| [Capturing game data](60-capturing-for-contributors.md) | For contributors: record the game's traffic while playing, clean it of personal data, send it in |
| **Project** | |
| [Project log](90-log.md) | Dated history |
| [Backup and private data](91-backup-and-privacy.md) | The backups, how to restore, what must not be shared |

## Building

The sources are in `docs/`. From `<repo>`: `mdbook build` (output in `book/`) or `mdbook serve --open` for a live preview.
