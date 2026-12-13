# Battle start format and wave events

- The answer to `battle/start` contains a `battle` object. The web app passes it to Unity unchanged; Unity parses it as `QuestBattleStartData` (`Zero.Battle`). Our server must produce exactly this JSON.
- **Six real server answers** ([The web app](../../docs/server/36-web-app.md#captures-of-the-games-traffic)): event quests `917001` (twice), `917002`, `917003` and main story `424103`, `424104`, in `data/sources/captures/event1740/battle_start_1.response.json` and `data/sources/captures/event1740-battles/*_battle_start.response.json` (private: they hold the account's deck). In all six the enemies' HP and attack equal `npcList` (13 enemy types), and a quest's `questData` is the same on every run except for the drops (`dropId`, decided per run; [Actions](33-actions.md#quests-and-battles-as-captured-2026-11-14-to-16)). The first one, compared with the prologue files: Same format as the prologue files, no type differences; it has about 200 more fields, mostly in `playerData` (KMF feature skills, transformations, `hasSubscription`, affector code groups), and lacks only story-specific ones (`chapterNo`, `chapterTitle`, `advData` numbers, `questDifficulty`).
- Two real examples ship with the game: `prologue_01.json` and `prologue_02.json` (copies were in the scratch folder, deleted 2026-12-07) ([how they were found](../../docs/server/34-events-and-quests.md#battle-start-data-shipped-with-the-game-verified-2026-11-12)). Everything below is read from the decompiled code and checked against these two files.
- A battle is a list of **waves**, each a list of **wave events** with a time in milliseconds. 35 event types: enemy spawns (at a base or a map position, at once or after N defeats), story scenes, an enemy map skill, and 14 tutorial navigation types.
- **Translation:** navigation lines are text inside wave events. Several lines in one field are separated by ASCII `,`, so a translated line must not contain `,` (use `、` or another character). `[HERO_NAME]` is replaced with the player's name, and gendered lines and voice cues are picked by the player's sex at run time.

## Top level

| Field | Content |
|---|---|
| `questData` | The battle: map, bases, conditions, waves, enemies, traps, story scenes |
| `playerData` | The player's deck as battle units, skills, player missions |
| `affiliationData` | List of `affiliationId` and `affiliationGroupId` |

The server's `battle/start` answer wraps this as `battle`, next to `userQuestResultId` and state rows ([Actions and state updates](33-actions.md)). Captured: top-level keys `battle`, `userCardList`, `userKnightmareFrameList`, `userQuestList`, `userQuestResultId`, `currentTime`, `resultCode`. The request body was `questId`, `deckType` (`MAIN1`), `userCardIdList`, `userKnightmareFrameIdList`.

## `questData`

| Field | Meaning |
|---|---|
| `questId`, `questName`, `questType`, `questDifficulty`, `chapterNo`, `chapterTitle`, `recommendedStrength`, `returnStaminaOnFail` | Labels and quest identity (`questType` e.g. `PROLOGUE`, `MAIN`, `EVENT`) |
| `enemyNum` | Number of enemies shown in the HUD |
| `mapDataNo`, `fieldData` (`fieldId`, `fieldType`, `name`, `enName`) | Terrain bundle `battlemapdata_<mapDataNo>` and the field background |
| `initialSortieCost`, `placeUnitMaxCount` | Start cost and how many units may be placed |
| `bgmFileName`, `bossBgmFileName` | BGM cue names (`Bgm_Btl_01`) |
| `playerBaseCampData`, `enemyBaseCampData` | Lists of `{ "position": { "x", "y" } }` on the panel grid. Enemy spawns refer to them by index |
| `winLoseConditionData` | `condition`, `parameters`, `description`. Conditions: `INVADED` (keep invasions below N), `INVADED_DESTROY_ALL_BOSS_1`/`_2`, `DESTORY_MAIN_TOWER` (sic), `TIME_INVADED_BOSS`, `TIME_INVADED_UNIQUE_BOSS_1`/`_2`, `TIME_INVADED_UNIQUE_RANK` |
| `missionData` | Three missions: `missionIdN`, `missionCodeN`, `missionParametersN`, `missionDescriptionN`. Codes: `UNIT_RETIRE`, `KNIGHTMARE_SKILL_GE`/`_LE`, `PILOT_SKILL`, `UNIT_WITHDRAW`, `UNIT_FORMATION`, `UNIT_PLACEMENT`, `SPECIFIC_PILOT`, `PLAYER_SKILL_USED`/`_UNUSED`, `GIMMICK_PLACEMENT` |
| `waveData` | The waves, see below |
| `npcStatusData` | One entry per enemy type, see below |
| `npcAttackRangeData` | `attackRangeId` and `attackRangeJson` (list of `{X, Y, index}` cells) |
| `npcPriorityData` | AI target logic per `priorityId`: `higherLogicCode` (`NORMAL`, `BLOCK_PLACEMENT`, `HP_LOW`, `TOWER`, ... 14 codes) and an optional parameter |
| `npcSkillData`, `npcKnightmareSkillData`, `npcAffectorData`, `npcAffectorCodeGroupData` | Enemy pilot and KMF skills and their effects (same shape as the player's skill data) |
| `placedGimmickData`, `userGimmickData`, `gimmickData`, `gimmickRangeData` | Traps placed on the map and their ranges |
| `advData` | `startAdvType`/`startAdvNo`, `endAdvType`/`endAdvNo`: story scenes before and after the battle |
| `challengeData`, `higherStrategicCommandData`, `conditionRate`, `conditionTotalLevel`, `playerInvalidateGimmickCodes`, `playerInvalidateAffectorCodes` | Only for challenge and strategic command battles (in the class, not in the prologue files) |
| `introTeamEntryUnitIndex1`, `resultUnitIndex` | Which unit appears in the intro and on the result screen |

## `npcStatusData` (one per enemy type)

`npcId`, names (`knightmareName`, `weaponName`, `nickname`, `charaName`, `enShortName`, `description`), `knightmareId`, `knightmareAssetId`, `pilotId`, `heroFlag`, `attribute`, `moveType` (`GROUND`, `FLOAT`, `FLY`), `attackMethodType` (`NEAR`, `FAR`, `BOTH`), `targetNum` and `targetNumDescription`, `attackRangeId`, `priorityId`, `aiType`, `hp`, `attackPoint`, `attackAccuracy`, `attackIntervalMilliSeconds`, `defensePoint`, `avoidance`, `moveSpeedMilliSeconds` (time per panel), `moveSpeedMilliSecondsWhenTurn`, `enemyType`, `isBoss`, `isOneOnOne`, `isPilotUnknown`, `pilotSkillId1` to `6` with `pilotSkillLevel1` to `6`, `knightmareSkillLevel`, `affiliation`, `kmfAffiliation`.

`aiType` names a local behaviour tree (`Data/AI/UnitAI<number>`): `DEFENSE_UNIT_AI` 1, `OFFENSE_UNIT_STOP_AI` 2, `DEFENSE_UNIT_AGGRESSIVE_AI` 3, `OFFENSE_UNIT_NEAR_TYPE_AI` 101, `OFFENSE_UNIT_FAR_TYPE_AI` 102, `..._NEAR_TYPE_AVOID_OPPONENT_AI` 103, `..._FAR_TYPE_STOP_IN_RANGE_AI` 104, `..._AVOID_OPPONENT_AI_2` 105, `..._AI_2_AIM_MAIN_TOWER` 106, `..._FAR_TYPE_STOP_ON_ACTION_AI` 107, `OFFENSE_UNIT_AGGRESSIVE_AI` 108, `ONE_ON_ONE_ENEMY` 201, `GUILD_RAID_BOSS` 301, `GUILD_RAID_BOSS_NO_JUMP` 302.

## `playerData`

`isCleared`, `clearRank`, `sex`, `playerMissionData`, `pilotStatusData` (per deck pilot: `userPilotId`, `pilotId`, level, `hp`, near and far attack adjust, accuracy and interval, `defenseAdjust`, `avoidance`, `sortieCost`, `maxBlockingCount`, `relocationTime`, `priorityId`, `pilotSkillId1`.., `attribute`), `knightmareStatusData` (per KMF: `knightmareId`, `attackPoint`, `defensePoint`, `moveSpeedMilliSeconds`, `attackRangeId`, `knightmareSkillId` and level, `aiType`, `sortieCost`), `attackRangeData`, `priorityData`, `pilotSkillData`, `knightmareSkillData`, `affectorData`, `expeditionData` (expedition HP carry-over), `closeFunction`. Our server builds it from the account's deck and the local `cardList` and `knightmareFrameCustomizeList`.

## Waves

`waveData` is a list of `{ "timeMilliSeconds", "waveEventData": [...] }`. Each event:

| Field | Meaning |
|---|---|
| `waveEventType` | One of the types below |
| `timeMilliSeconds` | When the event fires, counted from the wave start |
| `npcId` | Enemy type to spawn (must be in `npcStatusData`) |
| `parameters1` to `parameters14` | Strings, meaning per type |
| `dropId` | Drop carried by this enemy, a random id decided by the server per run; the client sends the collected ones back in `battle/end` (`dropIdList`), one reward each |
| `advType`, `advNo` | Story scene for `PLAY_ADV` |
| `naviPilotId`, `naviPilotName` | Speaker of a navigation line (`[HERO_NAME]` allowed) |
| `eventTiming` | Navigation only: wait for a trigger instead of the time: `ON_ATTACK_RANGE`, `ON_DEFEAT_ENEMY`, `ON_RESULT_WIN`, `ON_RESULT_LOSE`, `ON_CAN_START_KNIGHTMARE_SKILL`, `ON_ONE_ON_ONE_KNIGHTMARE_SKILL`, `ON_ENEMY_REST_HP` |

Formats: a position is `"x,y"`, a list of positions is `"x,y;x,y"`, a direction is `0` to `3` (`NORTH`, `EAST`, `SOUTH`, `WEST`) or its name, a voice cue is `"<cue sheet>:<cue name>"`.

### Enemy spawns (verified in `WaveEventUtils`, `RuntimeWaveData`, `WaveEventFactory`)

| Type | Parameters |
|---|---|
| `ENEMY_AT_BASE_LOCATION` | `p1` enemy base index, `p2` direction, `p3` relay points (`"x,y;x,y"`, read by `WaveEventUtils.RelayPoints`; empty in the prologue) |
| `ENEMY_AT_POSITION` | `p1` `"x,y,direction"`, `p2` wait in ms before it starts walking, `p3` relay points |
| `ENEMY_START_AT_POSITION` | Like `ENEMY_AT_POSITION`, but placed when the battle starts; `timeMilliSeconds` must be 0 (the game's validator complains otherwise) |
| `UNIQUE_BOSS_ENEMY_AT_POSITION`, `UNIQUE_BOSS_ENEMY_START_AT_POSITION` | Boss versions of the two above |
| `EVENT_RAID_BOSS_ENEMY_AT_POSITION`, `EVENT_RAID_BOSS_ENEMY_START_AT_POSITION` | Guild raid boss versions |
| `DEFEAT_COUNT_ENEMY_AT_BASE_LOCATION`, `DEFEAT_COUNT_ENEMY_AT_POSITION`, `DEFEAT_COUNT_RAID_BOSS_AT_POSITION`, `DEFEAT_COUNT_UNIQUE_BOSS_AT_POSITION` | Same parameters as the matching spawn, plus `p4` = spawn once this many enemies are defeated |
| `SPECIFIC_DEFEAT_COUNT_...` (4 variants) | Plus `p5` = count only defeats of this unit id |

Ground units are not spawned on `NoGround` panels. For each spawn the game adds two internal events itself: `ENTRY_BOSS_ENEMY_UNIT(_AT_POSITION)` (the entry animation) and `PATH_ENEMY_UNIT(_POSITION)` (shows the route shortly before). **Do not send `PATH_*` or `ENTRY_BOSS_*` events.** `ALLY_AT_POSITION` exists but does nothing.

### Other events

| Type | Parameters |
|---|---|
| `PLAY_ADV` | `advType`, `advNo` (story scene, for example `Prologue`, `Prologue_OP0040_4`), `p1` = `1` to treat it as an archive replay |
| `ENEMY_MAP_SKILL` | `p1` pilot id, `p2` target positions `"x,y;x,y"`, `p3` voice cue |

### Navigation (tutorial) events

All navigation lines follow one pattern: a group of **facial ids** (`"0,20"`), **messages** (comma-separated lines) and **voice cues** (comma-separated `sheet:cue`). Some types allow up to three such groups in a row (steps 1 to 3).

| Type | Parameters |
|---|---|
| `SHOW_NAVIGATION_SERIF_WINDOW` | `p1` window position (`TOP_LEFT`, `TOP_RIGHT`, `BOTTOM_LEFT`, `BOTTOM_RIGHT`), `p2` facial ids, `p3` messages, `p4` voice cues, `p5` speaker is an enemy (`0`/`1`), `p6` keep window open, `p7` with mask, `p8` auto advance |
| `SHOW_NAVIGATION_FOCUS_ARROW` | `p1` target type (`GLOBAL_COST`, `GLOBAL_COST_GAUGE`, `PLACE_UNIT_COUNT`, `DEFEAT_COUNT`, `INVADED_COUNT`, `PLAYER_BASE_CAMP`, `ENEMY_BASE_CAMP`, `ENEMY_UNIT`, `TARGET_PANEL`, `ICON_SORTIE_COST`, `ICON_ATTACK_METHOD`, `TARGET_UNIT_ICON`, `ALL_UNIT_ICON`, `UNIT_TRAP_SWITCH_BUTTON`), `p2` facial ids, `p3` messages, `p4` voice cues, `p5` base index, position or unit index (depends on the target), `p6` keep window |
| `SHOW_NAVIGATION_UNIT_DETAIL` | `p1` focus target type, `p2` unit index, then three groups in `p3` to `p11` |
| `SHOW_NAVIGATION_UNIT_PLACEMENT` | `p1` unit index, `p2` position, `p3` direction, then three groups in `p4` to `p12` |
| `SHOW_NAVIGATION_UNIT_CHANGE_DIRECTION` | `p1` unit index, `p2` direction, then three groups in `p3` to `p11` |
| `SHOW_NAVIGATION_UNIT_WITHDRAW` | `p1` unit index, then two groups in `p2` to `p7` |
| `SHOW_NAVIGATION_KNIGHTMARE_SKILL` | `p1` unit index, then two groups in `p2` to `p7` |
| `SHOW_NAVIGATION_PLAYER_SKILL` | `p1` position, then three groups in `p2` to `p10` |
| `SHOW_NAVIGATION_GIMMICK_PLACEMENT` | `p1` trap index, `p2` position, then three groups in `p3` to `p11` |
| `SHOW_NAVIGATION_ONE_ON_ONE_KNIGHTMARE_SKILL` | One group in `p1` to `p3` (usually with `eventTiming: ON_ONE_ON_ONE_KNIGHTMARE_SKILL`) |
| `SHOW_NAVIGATION_SWITCH_UNIT_TRAP` | One group in `p1` to `p3` |
| `SHOW_NAVIGATION_MASK`, `HIDE_NAVIGATION_MASK` | `p1` centre `"x,y"`, `p2` size `"w,h"`, `p3` anchor (`MiddleCenter`, ...) |

Messages pass through `ReplaceAboutPlayerInfo`: `[HERO_NAME]` becomes the player's name, and gendered text and voice cues use `Male`/`Female` variants (`_Male_Hero` in cue names).

## Checks the game runs on the data

- `ValidateWaveEventData`: `ENEMY_START_AT_POSITION` and `EVENT_RAID_BOSS_ENEMY_START_AT_POSITION` must have time 0.
- `ValidateOneOnOneEnemy`, `PathUniqueChecker`, `WaveDataPathCheck`: one-on-one enemies and the uniqueness of enemy routes.
- A JSON parse error stops the battle with "Push Battle: Json parse error" and is reported through the battle log (`SendBattleLog`), which on the real server goes to the server. Our server should accept and ignore these logs.
