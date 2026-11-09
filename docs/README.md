# Code Geass: Lost Stories – Analysis Notes

Notes on the PC (DMM) version of Code Geass: Lost Stories (ロススト), collected while preparing to decompile and analyse it.

## Quick facts

- Install folder: `D:\Games\codegeass` (~575 MB). The rest of the game, about 27 GB, is downloaded to `C:\Users\<user>\AppData\LocalLow\`.
- Engine: Unity 2021.3.45f2 with the Mono backend, so the game code is ordinary .NET.
- Asset bundles are not encrypted. Audio and video are, and the key is known.
- Story text is plain JSON (about 2.84 million unique characters). Most menus are a web app that gets its data from the server.

## How to read this book

| Page | Audience | Content |
|---|---|---|
| [Progress and next steps](00-progress.md) | Both | Current status, what comes next, open questions |
| [Game layout](10-game-layout.md) | You | Why the install is small, where the data lives, stale cache |
| [Bundles and catalog](11-bundles-and-catalog.md) | You | Asset bundle format and the Addressables catalog |
| [Audio and video](12-audio-and-video.md) | Both | CRIWARE files, the HCA key, decoding tests |
| [Code findings](13-code-findings.md) | Both | Server host, what `AES256` does, anti-cheat check |
| [Missing files audit](14-missing-files-audit.md) | Both | What is complete, what is missing, what only looks missing (2026-11-09) |
| [Code map](50-code-map.md) | Both | What is in the decompiled code, by layer and namespace |
| [Battle system](51-battle-system.md) | Both | State machine, damage formulas, skills and affector families, AI, waves |
| [Story engine and presentation](52-story-and-presentation.md) | Both | Story commands and their JSON fields, Live2D, KMF, Timeline, sound, title scenes |
| [Scene commands](53-scene-commands.md) | Both | The 51 commands that open native scenes: JSON, callbacks, callers, server data |
| [Battle UI, Timeline and text in the code](54-battle-ui-timeline-and-code-strings.md) | Both | The battle UI classes, the Timeline assets, caption lines, strings written into the code, what `monologue` shows |
| [Translation plan](20-translation-plan.md) | Both | The three text systems, the source decision, open questions |
| [Story text](21-story-text.md) | Both | Volume and format of the story JSON |
| [Menus and master data](22-menus-and-master-data.md) | Both | The web app and its server data |
| [Unity UI and fonts](23-unity-ui-and-fonts.md) | Both | Unity-side text and font coverage |
| [XUnity setup](24-xunity-setup.md) | Both | Setup steps and the checked claims |
| [Text baked into images](25-text-in-images.md) | Both | How many web images carry Japanese text (about 620 of 2,177) |
| [Tools](30-tools.md) | You | What is installed and what could be installed |
| [Own tool and scripts](31-own-tool.md) | Both | Planned Python CLI and the existing scripts |
| [Existing tooling](32-existing-tooling.md) | You | What other people have built, from a web search |
| [Tooling reference](02-tooling-reference.md) | Claude | Short paths and commands |
| [Offline server](40-offline-server.md) | Both | Can a local server replace the game's server? |
| [API analysis](41-api-analysis.md) | Both | Endpoints, auth headers, page loading, analysis backlog |
| [Boot sequence](42-boot-sequence.md) | Both | What the game requests at start: catalog, file list, web entry |
| [Per-account models](43-account-models.md) | Both | Field lists of the 39 per-account models for a fake account |
| [Native commands and transport](44-native-commands.md) | Both | The 224 Unity commands, TLS trust of the HTTP/2 client, other hosts |
| [Action responses and battle flow](45-actions-and-battle.md) | Both | How responses merge into state, unique keys, battle data, endpoint groups |
| [Web files, fetch log and cache history](46-web-files-and-fetch-log.md) | Both | Where the web files came from, every request sent to the game's server, the cache history |
| [Our server: overview and design](60-server-overview.md) | Both | What `offline-server/` does today, the sqlite design, build order, risks |
| [Tutorial flow](61-tutorial-flow.md) | Both | The tutorial states and calls the server has to implement |
| [Project log](90-log.md) | Both | Dated history and the old-to-new page map |
| [Backup and private data](91-backup-and-privacy.md) | Both | The 7z backup and what must not be shared |

The Markdown sources live in the `docs/` folder. The built book is in `book/`.

## Building

From `<repo>`: `mdbook build` (output in `book/`) or `mdbook serve --open` for a live preview.
