# Status and next steps

Updated 2026-11-15. Audience: you (humans). Where the project stands, what comes next, what waits on you, and what was decided. History: [Project log](../project/90-log.md). Commands: [Commands](01-commands.md). AI agents start at [Agent handoff](../agents/03-agent-handoff.md) instead.

## In short

- **The game runs against our own server**, in a test VM: it starts, logs in, and reaches the main menu with a ready-made test account (the "fixed user").
- **Working in the game:** the main menu, the profile, training, the gacha (with the real rates), the gacha exchange, the present box and deck formation.
- **Next:** quests and battles. New accounts and the tutorial come last.
- **Translation is on hold** (your decision).

## Where we stand

| Area | State | Page |
|---|---|---|
| Game data | Mapped; nothing needed is missing or encrypted in a way that matters. Update of 2026-11-12 checked | [Game data](../game/10-game-layout.md) |
| Audio and video | Key known; decoding is not needed (the game plays the original files). All voices decoded anyway | [Audio and video](../game/10-game-layout.md#audio-and-video-criware) |
| Game code | Decompiled and mapped: battle, story engine, scenes, debug code | [Game code](../game/12-game-code.md) |
| Story text | Extracted, 110,073 unique strings | [Story text](../game/20-translation.md#story-text) |
| Menus and master data | Web app complete locally, master data saved | [Menus and master data](../game/20-translation.md#menus-and-game-data) |
| Translation in the game | Not started (on hold). BepInEx runs in the test VM's game copy | [Loading into the game](../game/20-translation.md#how-a-translation-should-get-in) |
| The real server | What the game expects, read from its code and from four captures of real play | [Server documentation](../server/40-server-docs.md) |
| **Our server** | Boot, login, page data, the game's log; **main menu, profile, training, gacha, exchange, present box, decks** work in the VM. Not built: quests and battles, most other screens, new accounts and the tutorial | [Server documentation](../server/40-server-docs.md) |
| Testing | A Hyper-V VM runs a copy of the game against our server | [Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md) |
| Backup | Full backup plus a supplement for the 2026-11-12 update, both tested | [Backup and private data](../project/91-backup-and-privacy.md) |

## Next steps

| # | Step | Needs |
|---|---|---|
| 1 | **Quests and battles** in our server: the quest screens, starting and finishing a battle | Nothing to start; more battle captures would help (see below) |
| 2 | The remaining menu screens one by one (shop, missions, expedition, arena, ...) | Nothing; captures of their actions help |
| 3 | **New accounts and the tutorial** (last, your decision) | A capture of a fresh tutorial: a new DMM account and your OK |
| 4 | Translation of story and events (on hold) | Your go-ahead |

## Waiting on you

| What | By when |
|---|---|
| Capture more battles of **event 1740** (quests `917002`, `917003`)? | **The event ends 2026-11-18** |
| A **new DMM account** to capture the tutorial | No deadline; the biggest gap in our data |
| How contributors should **send in captures** (the [guide](60-capturing-for-contributors.md) only says "the maintainer") | No deadline |
| Whether to install BepInEx and XUnity in **this PC's game folder** (so far only in the VM copy) | No deadline |
| A **bonus KMF for Kallen** on the test banner 9001, if you want one | No deadline |

## Later

- **Chat:** the game connects chat to a fixed address (`wss://chat.lost-stories.net`). Our server should change that once chat matters.
- **Translation aids** (low priority): check videos for text burned into the picture, listen to voice lines for context. Decoding is otherwise not needed.

## Decided

- Translation by a human, offline and local, loaded into the game; no machine translation (2026-11-08). It gets into the game through a BepInEx plugin of our own, not by changing game files (2026-11-12). On hold since then.
- Our server works "the usual way": new account, tutorial, stored in a database (2026-11-09). For testing, a fixed ready-made account comes first; new accounts and the tutorial come last (2026-11-15).
- The English (global) version and its datamine are not used (2026-11-09). Debug files and endpoints are out of scope (2026-11-09).
- Our tools are Python, in one command-line tool, `cgls` (2026-11-13). The server is a Python prototype, to be rewritten in another language later; its documentation lives with it (2026-11-15).
- Traffic captures with mitmproxy, each with your OK; its certificate stays installed on this PC since 2026-11-15.
- No redubbing (2026-11-12).
- Gacha rates the captures lack are taken from the fan site appmedia.jp (2026-11-15).
