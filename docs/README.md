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
| [Progress and next steps](00-progress.md) | Both | Current status, what is done, what comes next |
| [Where is the game?](01-where-is-the-game.md) | You | Why the install is small and where the data lives |
| [Tools](04-tools.md) | You | What is installed and what still needs installing |
| [Analysis of the files](05-analysis.md) | You | What the downloaded files contain |
| [Existing tooling](06-existing-tooling.md) | You | What other people have built, from a web search |
| [Findings from the game code](07-code-findings.md) | You | Server host, what `AES256` does, HCA key search |
| [Wishlist: own tooling](08-wishlist.md) | Both | Planned Python/Rust script or TUI for the repeated tasks |
| [Translating the game](09-translation.md) | Both | Where all game text lives, its format and volume, the checked plan |
| [Tooling reference](02-tooling-reference.md) | Claude | Short paths and facts for tooling |
| [Earlier conversation notes](03-conversation-notes.md) | Both | Anti-cheat check and first translation feasibility notes |

The Markdown sources live in the `docs/` folder. The built book is in `book/`.

## Building

From `<repo>`: `mdbook build` (output in `book/`) or `mdbook serve --open` for a live preview.
