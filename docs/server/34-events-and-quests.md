# Events, quests and battle data

- **The real server cannot be asked for an ended event.** It picks events by its own clock. The game's archive only replays the story episodes this account cleared.
- **Quest definitions are local** for 4,902 quests, old event expeditions included. They come from cached server answers and are saved without account data in `local/work/server/offline/quests/`.
- **Every map is local,** including the story battle maps of old events. For events since 2025, each event's story battles very probably use maps `<group>001` to `<group>003` of the event's own map group.
- **Every story scene that a quest names is local** (935 of 935).
- **The game ships two complete battle start files** (the prologue battles). They show the real `battle/start` format offline, waves included.
- **Battle contents of normal quests are never local:** their waves, enemy stats and enemy skills come only from the server's `battle/start` answer. Player-side skills and the enemy AI behaviour trees are local.
- **An old event could be rebuilt** if someone supplies the waves and the enemy values. Six real `battle/start` answers were captured on 2026-11-14 and 16, all three battles of event 1740 among them ([The web app](36-web-app.md#captures-of-the-games-traffic)): in all of them the enemy values are exactly those of `npcList`.

## Asking the server for old events (read from the code, unverified against the server)

- Page requests (`/api/page/<Page>?value=<models>`) name only data lists, never an event or a date. The server chooses events by its own `currentTime`. Only `multifront/map/reset` takes an `eventId`, and it acts on a running event.
- The archive screen (`user/QuestArchive.js`) replays the **story** of ended events, only the episodes this account cleared (`closedUserQuestList`, private). Battles are not replayable.

## Quest definitions (verified 2026-11-12)

The server embeds the full quest object in every `userQuestList` row: map number, wave ids and start times, enemy NPC ids, drops, missions, open conditions, cost limits, and the story scene (`startStoryNo`, `startAdvNo`, `winAdvNo`, ...). `offline-server prepare quests` collects them from the raw cache copies and keeps only the quest object, no account fields: `local/work/server/offline/quests/quests.json` and `quests.tsv`. Since 2026-11-17 it also reads the split captures and writes the chapter objects (`chapters.json`, 66 chapters); with the fourth cache copy (`live-2026-11-17`) and the captures it finds 4,980 quests, 78 more than the table below, all main story ([Quests](../../server/docs/46-quests.md)).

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

Story events have an id; reruns reuse the old story (event 1720 replays story 1158, event 1740 replays story 1370). **An event's expedition quests use `eventId` = story id + 1** (story 1158 → quests 1159). `cgls server events` applies this rule: `local/work/server/offline/expedition_events.tsv`.

- **42 of the 47 expedition ids** match a named story event, from "リゾートビーチからの脱出！" (story 1003, 2022-07-07) to "これまでにありがとう。そして……" (story 1690, 2026-09-10).
- **5 ids have no story event** at id − 1: 1014, 1037, 1083, 1103, 1105 (10 to 22 quests each, permanent map groups `1010` to `1013`, `1027`, `1043`). Probably expeditions without their own story (campaigns or collaborations). Unverified.
- The running expedition `1371` belongs to story 1370, now rerun as events 1740 and 1741.

## Maps of old events (verified 2026-11-12, mapping partly inferred)

- **The catalog keeps old maps.** All 3,607 `battlemapdata_*` bundles are in the catalog and in the cache. The update of 2026-11-12 replaced 3 maps and removed none.
- **Each event has a map group** (the first 4 digits of `mapDataNo`). Its expedition and its story battles share it: event 1720 uses `1106xxx` (story battles `1106001` to `003`), event 1740 uses `1119xxx` (story battles `1119001` to `003`).
- **For the events since 2025 (map groups `1102` to `1139`), exactly the three maps `xxxx001` to `xxxx003` are used by no cached quest.** These are very probably the story battle maps of those events (*inferred* from 1720 and 1740). For 2023 events (`1014`, `1041` to `1047`), six maps `xxxx021` to `xxxx026` are unused, probably the same thing in an older layout. Table: `local/work/server/offline/event_map_groups.tsv`.
- 2,485 maps are used by a cached quest, 1,122 are not (219 of them in `2000xxx`, plus `_m` and `_s` variants), so raids and multi-front maps are among them too.
- A map bundle is terrain only: a grid of panels (`HighLand`, `NoEntry`, `NoPlacement`, `NoGround`, rotation), meshes and textures.

## Battle start data shipped with the game (verified 2026-11-12)

The prologue plays two battles without the server (`Prologue/PlayBattle.cs`). It loads `Data/BattleStartData/Prologue/prologue_01` and `_02` from the bundles `data_assets_data/battlestartdata/prologue/prologue_0N.bundle` and passes the text to the same battle scene as `battle/start`. Extracted with `cgls game textassets` to `local/work/scratch/battlestart/` (34 and 36 KB).

- **Same format as `battle/start`:** top level `questData`, `playerData`, `affiliationData`. `questData` holds everything the server would send: map, bases, win condition, missions, `waveData`, `npcStatusData`, `npcAttackRangeData`, `npcPriorityData`, `npcSkillData`, `npcAffectorData`, traps, `npcKnightmareSkillData`, `advData`. Field by field: [Battle start format](../../server/docs/35-battle-start-format.md).
- **Waves:** one wave each, 21 and 27 events. Types used: `ENEMY_AT_BASE_LOCATION`, `PLAY_ADV`, and six navigation types (serif window, focus arrow, mask, unit placement, one-on-one skill).
- **The navigator's lines are text inside the wave events** (`SHOW_NAVIGATION_SERIF_WINDOW`, `parameters3`), with a voice cue (`parameters4`). For translation: battle navigation text is not in the story JSON.
- **Enemy stats differ from `npcList`:** enemy 130602 has HP 1,800, attack 80, defense 20 in the prologue, but 6,988, 692 and 236 in `npcList`. Enemy 130101 is not in `npcList` at all. So the prologue does not use `npcList` values. **A real event battle does** ([The web app](36-web-app.md#captures-of-the-games-traffic), quest `917001`): enemy 110398 has HP 300, attack 50, defense 25 in both `battle/start` and `npcList`. Confirmed 2026-11-16 in all six captured battles (13 enemy types, event and main story): the server copies `npcList` for normal quests.
- `npcStatusData` also carries `aiType` (for example `OFFENSE_UNIT_NEAR_TYPE_AI`), `attackIntervalMilliSeconds`, `moveSpeedMilliSeconds` and `targetNum`.

### Enemy AI is local

`aiType` is an enum (`Zero.Unit/AIType.cs`): 15 values, from `DEFENSE_UNIT_AI` (1) and `OFFENSE_UNIT_NEAR_TYPE_AI` (101) to `GUILD_RAID_BOSS_NO_JUMP` (302). The game loads the behaviour tree `Data/AI/UnitAI<number>` from local bundles (14 trees plus 7 subtrees in `data_assets_data/ai/`). The server only names the type. Attack ranges (`Data/AttackRange`, 18 bundles) are local too, and the server also sends them as JSON (`attackRangeJson`).

## Where the battle data comes from (verified from the code, 2026-11-12)

- `quest/QuestBackground.js` posts `battle/start` and hands the server's `battle` object to Unity unchanged (`pushBattle(s.battle)`). The web app builds nothing itself.
- No cached answer contains `waveData`, `npcStatusData`, `npcSkillData` or enemy speeds: `battle/start` is a `POST`, which Chromium never caches.

| Battle data | Local? |
|---|---|
| Player pilots: stats, AI type, attack interval, card skills with affectors and the values per skill level | **Yes**, `cardList` (689 cards) |
| Player KMF: stats, move speed, attack range, KMF skill with affectors, transformations | **Yes**, `knightmareFrameCustomizeList` (305) |
| Affector codes and AI priorities | Yes, inside those lists and `affectorCodeGroupList` |
| Enemies: `hp`, `attack`, `defense`, `hitAccuracy`, `avoidRate`, KMF, boss flag, a text describing their behaviour | **Yes**, `npcList` (10,292). Every enemy KMF (260) is in the KMF list, with its skill and range |
| Enemy pilot skills (`pilotSkillId1` to `6` and levels), attack interval, move speed in ms, AI priority, attack range id | **No** for normal quests (only `battle/start` has them). Format and example values in the prologue files |
| Enemy AI behaviour | **Yes**, behaviour trees per `aiType` in local bundles |
| Waves: time, event type, parameters, NPC, drop, story scene | **No** (`waveData`). Only the wave ids and start seconds are in the quest |
| Traps placed on the map | No (`placedGimmickData`), trap types are local (`gimmickList`) |

`npcList` field names differ from `NpcStatusData` (`attack` vs `attackPoint`, `hitAccuracy` vs `attackAccuracy`, `avoidRate` vs `avoidance`). In the prologue files the values differ too (see above); in the captured event battle they are the same (see above).

## What only the server has (summary, 2026-11-13)

Only the contents of each battle must come from the server. The format is known ([Battle start format](../../server/docs/35-battle-start-format.md)); the values per quest are not.

**Battles: per quest, only in the `battle/start` answer**

| Part of `questData` | Local? | Note |
|---|---|---|
| `waveData`: spawns, timing, routes, defeat triggers, drops, story scenes | **No** | The biggest gap |
| `npcStatusData`: real HP, attack, defence, speed, attack interval, `aiType`, `priorityId` | **Partly** | HP, attack and defence match `npcList` in all six captured battles; speed, interval, `aiType`, `priorityId` are not in `npcList` |
| `npcSkillData`, `npcAffectorData`: enemy pilot skills and their effects | **No** | |
| `npcPriorityData`: target logic per enemy | Partly | The 14 codes are known, the choice per enemy is not |
| `placedGimmickData`: traps on the map | No | Trap types are local (`gimmickList`) |
| `npcKnightmareSkillData`, `npcAttackRangeData` | Mostly | Derivable from the enemy's KMF in the local list |
| Map, bases, win condition, missions, BGM, story before and after | **Yes** | Cached quest objects and map bundles |
| AI behaviour trees, attack ranges | **Yes** | Local bundles |
| `playerData` | **Yes** | Built by our server from the account and the local card and KMF lists |

Rewards after `battle/end` are computed by the server; our server defines its own drop tables and experience.

**Events**

| Part | Local? |
|---|---|
| Story text, scenes and voices of all 44 ended events and the running one | Yes |
| Quest lists of 42 old expeditions | Yes |
| Quest lists of old story events (episodes and 3 battles) | Only 1720 and 1740; the others follow the same pattern and can be written by hand |
| Event schedules and parameters (`eventList`, `endEventList`) | Yes, snapshot |
| Event shop, mission, point and ranking reward lists | **No**, only for screens this account opened |
| Raid, multi-front and guild lists (7 master lists) | **No** |
| Event images | Partly; the rest are probably fetchable |

**Consequence:** the server no longer sends old events, so nothing more can be fetched for them. Waves, enemy values, enemy skills and event shops and rewards must be written by us. Captures of running quests give realistic templates for enemy values, skill sets and wave pacing: event 1740's three battles are captured (2026-11-14 and 16), more permanent expedition or main story quests can be captured at any time (your OK, mitmproxy).

## Rebuilding an old event (assessment, untested in the game)

The client plays whatever `battle/start` returns, so our server could serve old events:

| Part | Source |
|---|---|
| Event screens, story episodes, quest list | Web app code local; quest objects of old expeditions local; story episodes local; episode quest lists for old story events must be written (pattern from 1720 and 1740: 3 battles, 10 episodes) |
| Map per battle | Local, candidates per event in `event_map_groups.tsv` |
| Enemy units and base stats | `npcList` (matches in all six captured battles) |
| Waves | **You** |
| Enemy skills, attack interval, speed, AI | Derivable in part from the enemy's KMF; pilot skills and timings must be guessed or captured. The captured battle has one enemy pilot skill: `720000` 近接ダメージ軽減(大), affector `7210` with `500` (melee damage halved) |
| Rewards, event shop, missions | Written by hand (item list local) |

**Story event 1740** (runs until 2026-11-18): all three battles, quests `917001` to `917003`, are captured (2026-11-14 and 16, [The web app](36-web-app.md#captures-of-the-games-traffic)). Answers in `local/work/captures/event1740/` and `event1740-battles/` (private).
