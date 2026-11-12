# Events, quests and battle data

Updated 2026-11-12. Audience: you and Claude. Related: [Offline server](40-offline-server.md), [Action responses](45-actions-and-battle.md), [Battle system](51-battle-system.md), [Story text](21-story-text.md), [Game data](10-game-layout.md).

## In short

- **The real server cannot be asked for an ended event.** It picks events by its own clock. The game's archive only replays the story episodes this account cleared.
- **Quest definitions are local** for 4,902 quests, old event expeditions included. They come from cached server answers and are saved without account data in `work/offline/quests/`.
- **Every map is local,** including the story battle maps of old events. For events since 2025, each event's story battles very probably use maps `<group>001` to `<group>003` of the event's own map group.
- **Every story scene that a quest names is local** (935 of 935).
- **Battle contents are never local:** waves, enemy stats, enemy skills and AI come only from the server's `battle/start` answer. Player-side skills are local; enemy skills are not.
- **An old event could be rebuilt** if someone supplies the waves and the enemy skills. One captured `battle/start` (your OK, mitmproxy) would show the exact format.

## Asking the server for old events (read from the code, unverified against the server)

- Page requests (`/api/page/<Page>?value=<models>`) name only data lists, never an event or a date. The server chooses events by its own `currentTime`. Only `multifront/map/reset` takes an `eventId`, and it acts on a running event.
- The archive screen (`user/QuestArchive.js`) replays the **story** of ended events, only the episodes this account cleared (`closedUserQuestList`, private). Battles are not replayable.

## Quest definitions (verified 2026-11-12)

The server embeds the full quest object in every `userQuestList` row: map number, wave ids and start times, enemy NPC ids, drops, missions, open conditions, cost limits, and the story scene (`startStoryNo`, `startAdvNo`, `winAdvNo`, ...). `scripts/quest_definitions.py` collects them from the three raw cache copies and keeps only the quest object, no account fields: `work/offline/quests/quests.json` and `quests.tsv`.

| Group | Battles | Story only |
|---|---|---|
| Main story | 897 | 800 |
| Challenge, side and entangle challenge | 729 | |
| Expedition, permanent | 632 | |
| **Expedition of 47 events** (quest `eventId` 1004 to 1691, plus 1371 for the running one) | 1,609 | |
| Story events 1720 (ended) and 1740 (running): 3 battles and 10 episodes each | 6 | 20 |
| Strategic command (6 events), multi-front 1730 | 33 | |
| Entangle, another character, daily, other | 68 | 108 |
| **Total** | **3,974** | **928** |

## Which event an expedition belongs to (verified 2026-11-12)

Story events have an id; reruns reuse the old story (event 1720 replays story 1158, event 1740 replays story 1370). **An event's expedition quests use `eventId` = story id + 1** (story 1158 → quests 1159). `scripts/event_tables.py` applies this rule: `work/offline/expedition_events.tsv`.

- **42 of the 47 expedition ids** match a named story event, from "リゾートビーチからの脱出！" (story 1003, 2022-07-07) to "これまでにありがとう。そして……" (story 1690, 2026-09-10).
- **5 ids have no story event** at id − 1: 1014, 1037, 1083, 1103, 1105 (10 to 22 quests each, permanent map groups `1010` to `1013`, `1027`, `1043`). Probably expeditions without their own story (campaigns or collaborations). Unverified.
- The running expedition `1371` belongs to story 1370, now rerun as events 1740 and 1741.

## Maps of old events (verified 2026-11-12, mapping partly inferred)

- **The catalog keeps old maps.** All 3,607 `battlemapdata_*` bundles are in the catalog and in the cache. The update of 2026-11-12 replaced 3 maps and removed none.
- **Each event has a map group** (the first 4 digits of `mapDataNo`). Its expedition and its story battles share it: event 1720 uses `1106xxx` (story battles `1106001` to `003`), event 1740 uses `1119xxx` (story battles `1119001` to `003`).
- **For the events since 2025 (map groups `1102` to `1139`), exactly the three maps `xxxx001` to `xxxx003` are used by no cached quest.** These are very probably the story battle maps of those events (*inferred* from 1720 and 1740). For 2023 events (`1014`, `1041` to `1047`), six maps `xxxx021` to `xxxx026` are unused, probably the same thing in an older layout. Table: `work/offline/event_map_groups.tsv`.
- 2,485 maps are used by a cached quest, 1,122 are not (219 of them in `2000xxx`, plus `_m` and `_s` variants), so raids and multi-front maps are among them too.
- A map bundle is terrain only: a grid of panels (`HighLand`, `NoEntry`, `NoPlacement`, `NoGround`, rotation), meshes and textures.

## Where the battle data comes from (verified from the code, 2026-11-12)

- `quest/QuestBackground.js` posts `battle/start` and hands the server's `battle` object to Unity unchanged (`pushBattle(s.battle)`). The web app builds nothing itself.
- No cached answer contains `waveData`, `npcStatusData`, `npcSkillData` or enemy speeds: `battle/start` is a `POST`, which Chromium never caches.

| Battle data | Local? |
|---|---|
| Player pilots: stats, AI type, attack interval, card skills with affectors and the values per skill level | **Yes**, `cardList` (689 cards) |
| Player KMF: stats, move speed, attack range, KMF skill with affectors, transformations | **Yes**, `knightmareFrameCustomizeList` (305) |
| Affector codes and AI priorities | Yes, inside those lists and `affectorCodeGroupList` |
| Enemies: `hp`, `attack`, `defense`, `hitAccuracy`, `avoidRate`, KMF, boss flag, a text describing their behaviour | **Yes**, `npcList` (10,292). Every enemy KMF (260) is in the KMF list, with its skill and range |
| Enemy pilot skills (`pilotSkillId1` to `6` and levels), attack interval, move speed in ms, AI priority, attack range id | **No.** `NpcStatusData` has these fields; no local list does |
| Waves: time, event type, parameters, NPC, drop, story scene | **No** (`waveData`). Only the wave ids and start seconds are in the quest |
| Traps placed on the map | No (`placedGimmickData`), trap types are local (`gimmickList`) |

`npcList` field names differ from `NpcStatusData` (`attack` vs `attackPoint`, `hitAccuracy` vs `attackAccuracy`, `avoidRate` vs `avoidance`). Whether the values are the same is unverified until a `battle/start` is captured.

## Rebuilding an old event (assessment, untested in the game)

The client plays whatever `battle/start` returns, so our server could serve old events:

| Part | Source |
|---|---|
| Event screens, story episodes, quest list | Web app code local; quest objects of old expeditions local; story episodes local; episode quest lists for old story events must be written (pattern from 1720 and 1740: 3 battles, 10 episodes) |
| Map per battle | Local, candidates per event in `event_map_groups.tsv` |
| Enemy units and base stats | `npcList` (probably) |
| Waves | **You** |
| Enemy skills, attack interval, speed, AI | Derivable in part from the enemy's KMF; pilot skills and timings must be guessed or captured |
| Rewards, event shop, missions | Written by hand (item list local) |

**Time-limited:** story event 1740 runs until 2026-11-18. A captured `battle/start` of one of its battles (`917001` to `917003`) would show the real format and values.
