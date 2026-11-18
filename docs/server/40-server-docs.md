# Server documentation

The server's documentation is **not part of this book**. Since 2026-11-15 it lives with the server's source, in `offline-server/docs/` (index: `offline-server/docs/README.md`). It is the specification for a later rewrite of the prototype in another language: what the game expects from its server, and how our prototype answers.

Open those files in an editor or a repository viewer. The links below work there but not in the rendered book, because they point outside it.

| Page | Content |
|---|---|
| [Index](../../offline-server/docs/README.md) | Why the pages live there, rules, related pages |
| [Replacing the server](../../offline-server/docs/30-replacing-the-server.md) | Can a local server replace the real one? Hosts, the BepInEx redirect, login and start arguments, API |
| [Boot sequence and transport](../../offline-server/docs/31-boot-sequence.md) | What the game requests at start, native commands, certificates |
| [Account models](../../offline-server/docs/32-account-models.md) | Field lists of the per-account data |
| [Actions and state updates](../../offline-server/docs/33-actions.md) | How actions update state, every endpoint, rewards |
| [Battle start format](../../offline-server/docs/35-battle-start-format.md) | The `battle/start` JSON field by field, all wave event types |
| [Design and status](../../offline-server/docs/40-our-server.md) | Our server: status, routes, accounts, actions, fixed user, build order |
| [Tutorial flow](../../offline-server/docs/41-tutorial-flow.md) | The tutorial states and calls the server must handle |
| [Training](../../offline-server/docs/42-training.md) | The training screen: rooms, row states, actions, card levels |
| [Gacha](../../offline-server/docs/43-gacha.md) | What a gacha pull costs and answers: new cards, duplicates, points |
| [Present box](../../offline-server/docs/44-presents.md) | The inbox for rewards: its pages and receiving |
| [Deck formation](../../offline-server/docs/45-decks.md) | Decks: rows, slots, saving and names |
| [Quests](../../offline-server/docs/46-quests.md) | Quest and chapter rows, when a quest opens, story episodes |
| [Battles](../../offline-server/docs/47-battles.md) | Starting, ending and skipping a battle; where the battle data comes from |

Server-related pages that stay in this book: [Events, quests and battle data](34-events-and-quests.md), [The web app](36-web-app.md), [Testing in a Hyper-V VM](42-testing-in-a-vm.md).
