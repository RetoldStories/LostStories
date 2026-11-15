# Server documentation

Moved here from the project's `docs/` on 2026-11-15. Audience: whoever builds or rewrites the server, you and Claude.

The Python server in this folder is a **prototype**. It is meant to be hardened and rewritten in another language later. These pages are the specification for that: what the game expects from its server (read from the game's code and web app, and from one real capture), and how the prototype answers. They describe behaviour and wire formats, not Python; only [Design and status](40-our-server.md) refers to the prototype's modules.

Same rules as the project's notes (`AGENTS.md` in the repository root): numbered topic pages, every claim marked verified or unverified, absolute dates. **These pages are not part of the project's mdBook**; its page [Server documentation](../../docs/server/40-server-docs.md) only points here. Link to other server pages by file name and to the project's pages as `../../docs/<folder>/<page>.md`. A new page gets a line in the table below and in that pointer page.

## Pages

| Page | Content |
|---|---|
| **The game's server (what a replacement must do)** | |
| [Replacing the server](30-replacing-the-server.md) | Can a local server replace the real one? Hosts, the BepInEx redirect, login and start arguments, how the web app talks to the server |
| [Boot sequence and transport](31-boot-sequence.md) | What the game requests at start, native commands, certificates |
| [Account models](32-account-models.md) | Field lists of the per-account data |
| [Actions and state updates](33-actions.md) | How actions update state (merge keys, deletions, answer shape), every endpoint, rewards |
| [Battle start format](35-battle-start-format.md) | The `battle/start` JSON field by field, all wave event types |
| **Our server** | |
| [Design and status](40-our-server.md) | The prototype: status, routes, settings, logging, store, accounts, actions, fixed user, build order, tests |
| [Tutorial flow](41-tutorial-flow.md) | The tutorial states and calls the server must handle |
| [Training](42-training.md) | The training screen: rooms, row states, actions, bonus level-ups, card levels, our implementation |
| [Gacha](43-gacha.md) | Banners, pick-ups, what a pull costs and answers, our implementation |
| [Present box](44-presents.md) | The inbox for rewards: its pages, receiving, our implementation |
| [Deck formation](45-decks.md) | Decks: rows, slots, saving and names, our implementation |

## Related pages that stay in `docs/`

Project research that the server uses but that is not a server specification:

- [Events, quests and battle data](../../docs/server/34-events-and-quests.md): what local data exists for quests and events, and what a battle needs from the server.
- [Web files and request log](../../docs/server/36-web-files-and-requests.md): where the web app files came from, every request sent to the real server, the traffic capture of 2026-11-14.
- [Testing in a Hyper-V VM](../../docs/server/42-testing-in-a-vm.md): running the real game against the server.
- [BepInEx and our plugin](../../docs/tooling/53-our-bepinex-plugin.md): the redirect and the log forwarding (`POST /cgls/log`).
- [Our CLI and scripts](../../docs/tooling/51-cli.md#our-server-offline-server): how to run, lint and test the prototype.
