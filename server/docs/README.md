# Server documentation

The Python server in this folder is a **prototype**. It is meant to be hardened and rewritten in another language later. These pages are the specification for that: what the game expects from its server (read from the game's code and web app, and from captures of real play), and how the prototype answers. They describe behaviour and wire formats, not Python; only [Design and status](40-our-server.md) refers to the prototype's modules.

Same rules as the project's notes (`CLAUDE.local.md` in the repository root): numbered topic pages, every claim marked verified or unverified, absolute dates. **These pages are not part of the project's mdBook**; its page [Server documentation](../../docs/server/40-server-docs.md) only points here. Link to other server pages by file name and to the project's pages as `../../docs/<folder>/<page>.md`. A new page gets a line in the list below and in that pointer page.

## Pages

### The game's server (what a replacement must do)

- [Replacing the server](30-replacing-the-server.md): can a local server replace the real one? The BepInEx redirect, login and start arguments, how the web app talks to the server.
- [Boot sequence and transport](31-boot-sequence.md): what the game requests at start, native commands, certificates.
- [Account models](32-account-models.md): field lists of the per-account data.
- [Actions and state updates](33-actions.md): how actions update state (merge keys, deletions, answer shape), every endpoint, rewards.
- [Battle start format](35-battle-start-format.md): the `battle/start` JSON field by field, all wave event types.

### Our server

- [Design and status](40-our-server.md): the prototype's status, routes, settings, logging, store, accounts, actions, fixed user, build order, tests.
- [Tutorial flow](41-tutorial-flow.md): the tutorial states and calls the server must handle.
- [Training](42-training.md): the training screen with its rooms, row states, actions, bonus level-ups, card levels, our implementation.
- [Gacha](43-gacha.md): banners, pick-ups, what a pull costs and answers, our implementation.
- [Present box](44-presents.md): the inbox for rewards, its pages, receiving, our implementation.
- [Deck formation](45-decks.md): deck rows, slots, saving and names, our implementation.
- [Quests](46-quests.md): quest and chapter rows, when a quest opens, story episodes, our implementation.
- [Battles](47-battles.md): `battle/start`, `battle/end`, `battle/skip`, where the battle data comes from, our implementation.
- [Shop](48-shop.md): the shop page, the shops and their reset times, `shop/buy` as captured, our implementation.
- [Battles](47-battles.md): `battle/start`, `battle/end`, `battle/skip`, daily quests, where the battle data comes from, our implementation.
- [Pilot enforcement](50-cards.md): the compose screen's actions (experience, trust, limit break, features, revision) as captured on 2026-12-06, our implementation.
- [Missions](51-missions.md): the mission lists, what each mission counts, receiving the rewards, as captured on 2026-12-06, our implementation.
- [Profile settings](52-profile.md): 12 of the 14 `gameUser` actions (name, comment, sex, birthday, emblem, BGM, background, home KMFs, pilots shown, flags), read from the web app code; `review/reject` and `initialize` are left out.
- [Knightmare frames](54-kmf.md): carry in and out, dismantle, development start, colouring, flags, and the parts (select, unlock, revision); from the captures of 2026-12-06, the part strength is approximate.
- [Expeditions](53-expeditions.md): the permanent areas, the sortie, the stage battles with their carried HP, skip and return; start, skip and the stage battles are from the capture of 2026-12-06.
- [Guild](55-guild.md): the guild home, chat, item requests, skills and missions as recorded on 2026-12-06; not built yet.
- [Login bonus](49-login-bonus.md): the daily login on the first menu page, the weekly tables and the total milestones, our implementation.

## Related pages that stay in `docs/`

Project research that the server uses but that is not a server specification:

- [Events, quests and battle data](../../docs/server/34-events-and-quests.md): what local data exists for quests and events, and what a battle needs from the server.
- [The web app](../../docs/server/36-web-app.md): where the web app files came from, every request sent to the real server, the traffic capture of 2026-11-14.
- [Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md): running the real game against the server.
- [BepInEx and our plugins](../../docs/tooling/53-bepinex.md): the redirect and the log forwarding (`POST /cgls/log`).
- [Our CLI and scripts](../../docs/tooling/51-cli.md#our-server-server): how to run, lint and test the prototype.
