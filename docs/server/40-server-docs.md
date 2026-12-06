# Server documentation

The server's documentation is **not part of this book**. Since 2026-11-15 it lives with the server's source, in `server/docs/` (index: `server/docs/README.md`). It is the specification for a later rewrite of the prototype in another language: what the game expects from its server, and how our prototype answers.

Open those files in an editor or a repository viewer. The links below work there but not in the rendered book, because they point outside it.

| Page | Content |
|---|---|
| [Index](../../server/docs/README.md) | Why the pages live there, rules, related pages |
| [Replacing the server](../../server/docs/30-replacing-the-server.md) | Can a local server replace the real one? The BepInEx redirect, login and start arguments, API |
| [Boot sequence and transport](../../server/docs/31-boot-sequence.md) | What the game requests at start, native commands, certificates |
| [Account models](../../server/docs/32-account-models.md) | Field lists of the per-account data |
| [Actions and state updates](../../server/docs/33-actions.md) | How actions update state, every endpoint, rewards |
| [Battle start format](../../server/docs/35-battle-start-format.md) | The `battle/start` JSON field by field, all wave event types |
| [Design and status](../../server/docs/40-our-server.md) | Our server: status, routes, accounts, actions, fixed user, build order |
| [Tutorial flow](../../server/docs/41-tutorial-flow.md) | The tutorial states and calls the server must handle |
| [Training](../../server/docs/42-training.md) | The training screen: rooms, row states, actions, card levels |
| [Gacha](../../server/docs/43-gacha.md) | What a gacha pull costs and answers: new cards, duplicates, points |
| [Present box](../../server/docs/44-presents.md) | The inbox for rewards: its pages and receiving |
| [Deck formation](../../server/docs/45-decks.md) | Decks: rows, slots, saving and names |
| [Quests](../../server/docs/46-quests.md) | Quest and chapter rows, when a quest opens, story episodes |
| [Battles](../../server/docs/47-battles.md) | Starting, ending and skipping a battle; where the battle data comes from |
| [Shop](../../server/docs/48-shop.md) | The shop page, the shops and their reset times, `shop/buy` as captured |
| [Battles](../../server/docs/47-battles.md) | Starting, ending and skipping a battle; daily quests; where the battle data comes from |
| [Pilot enforcement](../../server/docs/50-cards.md) | The compose screen's actions (experience, trust, limit break, features, revision) as captured on 2026-12-06 |
| [Missions](../../server/docs/51-missions.md) | The mission lists, what each mission counts, receiving the rewards, as captured on 2026-12-06 |
| [Profile settings](../../server/docs/52-profile.md) | The favorite pilot and the menu pilot, read from the web app code |
| [Knightmare frames](../../server/docs/54-kmf.md) | Carry in and out, dismantle, development start, colouring and the parts of a KMF; the part strength is approximate |
| [Guild](../../server/docs/55-guild.md) | The guild home, chat, item requests, skills and the six guild missions, as recorded; not built |
| [Expeditions](../../server/docs/53-expeditions.md) | The permanent expedition areas, the sortie, the stage battles with carried HP, skip and return |
| [Login bonus](../../server/docs/49-login-bonus.md) | The daily login on the first menu page, the weekly tables and the total milestones |

Server-related pages that stay in this book: [Events, quests and battle data](34-events-and-quests.md), [The web app](36-web-app.md), [Testing in a Hyper-V VM](42-testing-in-a-vm.md).
