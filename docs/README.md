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
| [Progress and next steps](00-progress.md) | **Start here.** Status, next steps, open questions |
| **Game** | |
| [Game data](10-game-layout.md) | Where the data lives, bundles and catalogs, stale and missing files |
| [Audio and video](12-audio-and-video.md) | The key, decoding, the voice batch |
| [Game code](50-code-map.md) | What the decompiled code holds, server address, anti-cheat, debug code |
| [Battle system](51-battle-system.md) | Fight flow, damage formula, skills (affectors), AI |
| [Story engine and scenes](52-story-and-presentation.md) | Story commands, text fields, presentation, scene commands |
| **Translation** | |
| [Translation](20-translation-plan.md) | Decision, where all the text is, caption lines, code strings, fonts |
| [Story text](21-story-text.md) | Volume, format, markers, how a translation gets in |
| [Menus and master data](22-menus-and-master-data.md) | The web app and the data the server sends |
| [XUnity setup](24-xunity-setup.md) | Install steps and pitfalls (not done) |
| [Text baked into images](25-text-in-images.md) | Web images and Unity textures with Japanese text |
| **Real server** | |
| [Offline server](40-offline-server.md) | Can a local server replace the real one? Hosts, DMM login, API |
| [Boot sequence and transport](42-boot-sequence.md) | What the game requests at start, native commands, certificates |
| [Account models](43-account-models.md) | Field lists of the per-account data |
| [Action responses](45-actions-and-battle.md) | How actions update state, endpoints, battle data |
| [Web files and request log](46-web-files-and-fetch-log.md) | Where the web files came from, every request sent to the server |
| [Events, quests and battle data](47-events-and-quests.md) | Old and running events, local quest definitions, event maps, what a battle needs |
| [Battle start format](48-battle-start-format.md) | The `battle/start` JSON field by field, all wave event types and their parameters |
| **Our server** | |
| [Our server: design](60-server-overview.md) | Status, design, build order |
| [Tutorial flow](61-tutorial-flow.md) | The tutorial states and calls our server must handle |
| **Tooling** | |
| [Tools](30-tools.md) | Installed tools, candidates, what exists online |
| [Scripts](31-own-tool.md) | Our scripts, the planned tool |
| [Tooling reference](02-tooling-reference.md) | Short paths and commands (for Claude) |
| **Project** | |
| [Project log](90-log.md) | Dated history |
| [Backup and private data](91-backup-and-privacy.md) | The backup and what must not be shared |

## Building

The sources are in `docs/`. From `<repo>`: `mdbook build` (output in `book/`) or `mdbook serve --open` for a live preview.
