# Battle system

Date: 2026-11-08. Audience: you and Claude. Related: [Code map](50-code-map.md), [Action responses and battle flow](45-actions-and-battle.md), [Native commands](44-native-commands.md).

**Method:** read-only, from `work/src` (`Zero.Battle*`, `Zero.Unit*`, `Zero.AI.BehaviorTree`). **Nothing was run.** Verified from code unless marked *inferred*. Only the entry points, the state machine, the damage code and the naming structure were read; the 336 affector classes (families and parameters were mapped on 2026-11-09, see below) are mapped by script, and the UI classes are described in [Battle UI, Timeline and text in the code](54-battle-ui-timeline-and-code-strings.md).

## Result first

1. **The fight is simulated entirely in the client**, in real time on a map of panels. The server only supplies the start data and receives the result ([Action responses and battle flow](45-actions-and-battle.md)).
2. **The damage formula is simple and visible.** Base damage is `attack² / (attack + defense)`, then adjusted by many multipliers. Avoidance and critical hits use accuracy against avoidance. See below.
3. **Almost all skills are data, not code.** About 281 `AffectorCode` values (buffs, debuffs, damage types, stuns, regeneration and more) are implemented by 336 affector classes. A skill is a list of affector codes with parameters, which come from the start data.
4. **Enemy behaviour is behavior trees** (BehaviorDesigner) built from small tasks (47 task and helper classes), selected per unit by an `AIType`.
5. **Rewards and drops are not computed here.** The client reports `dropIdList`, `clearRank` and mission flags. The server turns them into rewards.
6. **Four battle modes:** `NORMAL`, `ARENA`, `ARENA_DEFENSE_SETTING`, `GUILD_RAID`.

## Structure

| Namespace | Files | Content |
|---|---|---|
| `Zero.Battle` | 441 | The scene controller, units, map, waves, traps, towers, damage, timers, start data parsing, validation, navigation (tutorial hints), instant affector data |
| `Zero.Battle.Affector` | 336 | Skill effects. Prefixes: `Active*` (61), `Passive*` (32), `Affiliation*` (26), `Damage*` (21), `Kmf*` (16), `Adjust*` (9), regeneration, stop, stun, slow and more |
| `Zero.Battle.UI` | 262 | Unit panels, trap and tower panels, skill palettes, placement, navigation, one-on-one, arena and raid UI. Inventory and the text in them: [Battle UI, Timeline and text in the code](54-battle-ui-timeline-and-code-strings.md) |
| `Zero.Battle.Unit.Skill` | 50 | Skill conditions and timing (timers, "while alive", "every N", dead and alive triggers, placement triggers) |
| `Zero.Battle.AI` | 47 | Behavior tree tasks |
| `Zero.Battle.AI.Guild.Raid` | 27 | Raid boss tasks |
| `Zero.Battle.Arena`, `.Arena.DefenseSetting`, `.UI.Arena` | 23, 16, 7 | Arena fights and the defense setup scene |
| `Zero.Battle.Recorder.Mission` | 13 | Mission achievement recorders |
| `Zero.Battle.Guild.Raid` | 10 | Guild raid battle |
| `Zero.Unit` | 97 | Unit status, AI types, action types, `AffectorCode` |

## Flow

- **Scene states:** `INITIALIZE`, `START`, `LOOP`, `WIN`, `LOSE`, `RETRY`, `INITIALIZE_ERROR` (`BattleSceneStateType`).
- **Initialise:** parse the start JSON (`QuestBattleStartData` or `ArenaBattleStartData`), build the map and field, load the resources of every enemy unit, create the win and lose condition, set up controllers, then call back to the web page with `BattleLoadedData`.
- **Sub states** (`BattleSubStateType`, 43 values) describe what the player is doing during `LOOP`: normal play, unit and skill detail panels, placing units, pilot, KMF and player skills, pause and settings, trap placement, the many navigation (tutorial) states, boss entry and death, one-on-one scenes, unit union, weapon change, raid boss skill moves.
- **End options:** `Retry`, `Retire`, `RetryWeakened`. Death reasons: `DAMAGED`, `FALL_OUT`, `PLAYER_SKILL`, `USED_TRAP`.
- **Result:** `IBattleResultData`, serialised as `QuestBattleResultData` or `ArenaBattleResultData`, goes back through the callback and becomes the `battleResult` that the web page posts.

## Waves and win conditions

- **Waves** (`WaveController`) are lists of events from the quest data. `WaveEventType` has 36 values: story (`PLAY_ADV`), allied and enemy spawns at the base or at a position, boss entries, enemy paths, map skills, defeat-count triggers (general and specific, for enemy, raid boss and unique boss), and the tutorial navigation hints.
- **Win and lose conditions** (`WinLoseConditionFactory`): destroy the main tower, being invaded, destroy all bosses (optionally required), and timed variants for boss invasion (`TimeInvadedBoss`, `UniqueBoss1`, `UniqueBoss2`, `UniqueRank`). The result type is `NONE`, `WIN` or `LOSE`.
- **Missions** (the three per quest) are tracked by recorders: unit placement, formation, retire and withdraw, trap placement, pilot, KMF and player skill use, specific pilots.

## Damage (verified in `DamageComponent.cs`, `CharacterUnitStatus.cs`)

- **Stats:** `TotalAttackPoint` is `PassiveAttackPoint` times a clamped rate derived from `ActiveAttackAdjust`. `TotalDefensePoint` works the same way. Accuracy and avoidance are `BaseAttackAccuracy` and `BaseAvoidance` times their adjust rates. Passive values come from the start data, the active adjusts from affectors during the fight.
- **Base damage:** `attack * attack / (attack + defense)`, zero if both are zero (integer arithmetic on longs).
- **Normal attack:** total attack point, then the chain of adjusts (damage neutralisation, taken-damage increases, shield points, separate-attack attenuation). Multiply attacks use `1 + coefficient * permillage`, capped at 5, times the attack's multiplier. Units that ignore defense use zero defense.
- **Avoidance:** `p = 0.5 + 0.5 * clamp01(accuracy / avoidance)` (1 if avoidance is not above 0). The attack avoids when a random value is above `p`.
- **Critical hit:** `0.05 * accuracy / avoidance` is the chance, unless the attacker has guaranteed criticals.
- **Damage kinds:** `DamageType` plus info classes for constant, multiply, percentage and remaining-percentage attacks.

## Skills (affectors)

- `AffectorCode` has 281 values. The first ones: `DAMAGE_MULTIPLY_ATTACK` and variants, `DAMAGE_CONSTANT_ATTACK`, `DAMAGE_PERCENTAGE_ATTACK`, `SLIP_DAMAGE`, `HASTE`, `SLOW`, `HEAL_GLOBAL_COST`, `ATTACK_BUFF` and `_IN_TIME`, `DEFENSE_BUFF`, `ANTI_NEAR_BUFF` and so on. Prefix groups: `GET` (39), `AFFILIATION` (20), `DAMAGE` (16), `KMF` (14).
- Three factories create them: `BattlePassiveAffectorFactory`, `BattleActiveAffectorFactory` (an arena variant exists) and `BattleKmfSkillAffectorFactory`.
- `BattleAffectorCategory`: `ACTION`, `DECORATOR`, `COMPOSITE`, `CONDITIONAL` (a small composition model: conditions and decorators wrap actions).
- Instant affector data classes (19) cover absolute stop, sleep, slow, stun, stuck, thrust away, stealth removal, HP max debuff, taken-damage increases, endurance and KMF skill effects.

## AI

- BehaviorDesigner runs the trees (`BehaviorTreesController`, ticked manually, so the battle's time scale applies). Tasks derive from `BaseTask`.
- `AIType` has 15 values: defense unit, defense aggressive, offense stop, offense near and far types (with avoid-opponent and stop-in-range variants, one aiming at the main tower), offense aggressive, one-on-one enemy, guild raid boss (with and without jumping).
- Tasks: search target and path, check adjacent and blocking opponents, move to the next panel, jump and land, wait and acting waits, invoke KMF skills, shared blackboard values (battle side, path, direction).

## Map, units and extras

- Map panels carry high-land flags (jump and land tasks, `IsCurrentPanelHighLand`), map skills and props. Towers, traps (placeable, with their own damage and formation components) and a main tower are separate unit kinds.
- Units: player pilots with KMFs (`BattleCharacterUnit`), enemy units, tower units, trap units. Unit union and transformation exist (`UNIT_UNION`, `Zero.Battle.Transformation`).
- Pilot and KMF skills play cut scenes and Timeline sequences (`PlayKnightmareSkill`, `PreSkillCutin`, see [Story and presentation](52-story-and-presentation.md)).
- Battle logging: `Utils.SendBattleLog` writes detailed logs when `IsLoggingUser` is set. Where they go is unchecked.

## Relevance for a stand-in server

- The server does not need these rules to run a fight. It must produce the start data (stats, enemy list, quest data) and accept the result. The formulas above matter only for building plausible stats, not for validating results.
- `playerData.pilotStatusData` and `knightmareStatusData` carry the per-unit stats that these formulas consume. The account rows (`userCardList`) already hold `hp`, `strength`, `avoidRate`, `blockNum` and the attack fields, so a stand-in can copy them ([Per-account models](43-account-models.md)).

## Not read

- The individual affector classes (parameters per skill), the full UI, the map and pathfinding details, the guild raid and one-on-one modes, and the exact shape of every field in the start data beyond the trees in `work/offline/schema_*.json`.

## Affector families and parameters (analysis 2026-11-09)

Method: `scripts/affector_table.py` reads the three affector factories, the arena variant, the instant affector data classes and `ParameterMappingKeyNamePresets`, and writes `work/offline/affector_codes.tsv` (318 rows for the 281 codes). Static analysis of decompiled C# by pattern matching, so the grouping by name and the parameter lists are **heuristic**. Nothing was run.

### What the server sends for one affector

The start data carries a `BattleAffectorData` per skill effect (verified): `affectorId`, `affectorCode` (a string of the enum), `affectorTarget` (one of 35 `AffectorTarget` values such as `SELF`, `ALL_ALLIES`, `ALL_ENEMIES`, `GLOBAL_COST`, the `_IN_AR` and `_IN_KSR` range variants and the gimmick circles), `affectorTargetParameters` (comma list of ints), `priorityId`, `parameterNum`, `integerOrDecimal[]` and `unit[]` (how each parameter is displayed), `loopEffectFileName`, `loopSeCueName`, `affiliationType`, `affiliationId`, `charaId`, `assembledCharaId`, `moveType`, `targetSex`, `minimumDistanceToTarget`, `overwritesTimeToInfinity` and `isActiveOnDefenseOfArena`. The actual numbers are **positional**: `parameters` is a `string[]`, and each affector class names its positions through a preset (below).

### How the 281 codes are made

| Source | Codes |
|---|---|
| Passive factory (`BattlePassiveAffectorFactory`) | 126 |
| Active factory (`BattleActiveAffectorFactory`, also used for KMF skills) | 155 (4 codes exist in both) |
| Arena variant (`ArenaBattleActiveAffectorFactory`) | 18 additions or overrides, one of them (`HASTE_ARENA`) only there |
| Instant affector data classes (`Instant*AffectorData`, 19) | 19 (4 codes only there: `ALL_TAKEN_DAMAGE_INCREASE`, `NEAR_TAKEN_DAMAGE_INCREASE`, `FAR_TAKEN_DAMAGE_INCREASE`, `HP_MAX_DEBUFF_BARTER`) |

142 creator classes and 92 behaviour classes are used. 157 rows use the generic `NewBattleAffector` with a behaviour class and a parameter preset (the newer, data-driven style), the others use one class per code. 224 rows may target any character unit, the rest are limited to player units, enemy units, units without guild raid bosses and similar (8 target condition presets).

### Families (by name, 281 codes)

| Family | Codes | Examples |
|---|---|---|
| Stat buffs and debuffs | 39 | `ATTACK_BUFF`, `DEFENSE_DEBUFF`, `HP_MAX_BUFF`, `AVOIDANCE_BUFF_IN_TIME`, `ANTI_NEAR_BUFF` |
| Gimmick placement | 39 | `GET_GIMMICK_PIZZA`, `GET_GIMMICK_MAGDALA`, `GET_GIMMICK_KARUTA`, `GET_GIMMICK_TITAN_MODE` (one per event gimmick) |
| Damage reduction, neutralisation, shields | 37 | `ALL_DAMAGE_REDUCTION`, `NEAR_DAMAGE_NEUTRALIZATION`, `SHIELD`, `ENDURANCE_IN_TIME`, `INVINCIBLE` |
| Control | 28 | `STUN`, `STUCK`, `SLOW`, `HASTE`, `SLEEP`, `ABSOLUTE_STOP_IN_TIME` |
| Taken damage and damage increase | 24 | `ALL_TAKEN_DAMAGE_INCREASE`, `INCREASE_ALL_DAMAGE`, `MAX_DAMAGE_LIMIT_INCREASE` |
| Cost and timing | 20 | `SORTIE_COST_REDUCTION`, `GLOBAL_COST_DECREASE`, `SHORTEN_RELOCATION_TIME` |
| KMF skill gauge and rules | 19 | `KMF_SKILL_BOOST`, `KMF_SKILL_POINT_ACCUMULATE`, `STOCKABLE_KMF_SKILL_COUNT_INCREASE` |
| Movement, direction, panels, AI | 16 | `CAN_CHANGE_DIRECTION`, `OVERRIDE_MOVE_TYPE_TO_GROUND_IN_TIME`, `THRUST_AWAY`, `FORCED_RETIREMENT` |
| Blocking and unit count | 11 | `MAX_BLOCKING_COUNT_INCREASE`, `ADDITIONAL_PLACED_UNIT_COUNT` |
| Direct damage | 10 | `DAMAGE_MULTIPLY_ATTACK`, `DAMAGE_CONSTANT_ATTACK`, `DAMAGE_PERCENTAGE_ATTACK` |
| Healing and regeneration | 9 | `REGENERATION`, `RESURRECTION`, `PLAYER_UNIT_REVIVAL` |
| Stealth and targeting | 9 | `STEALTH_ENEMY`, `ATTRACT_UNIT`, `TARGET_FIXED` |
| Gimmick unlock and cost | 6 | `UNLOCK_GIMMICK_BY_TIMES_PLACED`, `REDUCED_GIMMICK_COST` |
| Removal of effects | 6 | `OBLIVION_OF_EFFECT`, `ERASE_OPPONENT_SIDE_AFFECTOR` |
| Slip damage (damage over time) | 3 | `SLIP_DAMAGE`, `OVERLAPPABLE_SLIP_DAMAGE` |
| Other | 5 | `EXP_BONUS`, `SEPARATE_ATTACK_COUNT_IN_TIME` |

Patterns across the families: **101 codes carry `_IN_TIME`** (timed effects with a duration, 47 of them have an untimed twin), **27 are affiliation-restricted** (`AFFILIATION_*`), 7 are area effects (`AREA_*`). A `GET_GIMMICK_*` code places a map object, so these are event specific.

### Named parameters

159 of the 318 rows name their parameters through a preset (the others read positions inside the class and were not resolved). The presets that occur:

| Parameters (in order) | Rows |
|---|---|
| `Adjust` | 39 |
| `Duration` | 21 |
| `Adjust`, `Duration` | 16 |
| `Count`, `DisplayParameter1` to `DisplayParameter5` (skill and gauge counters, 1 to 5 display values) | 39 |
| `Adjust`, `GimmickId` | 5 |
| `Adjust`, `Duration`, `Interval` | 3 |
| `Adjust`, `AffiliationOrGroup` | 3 |
| `Adjust`, `HpRate` | 3 |

Other key names in the presets: `Damage`, `Heal`, `Interval`, `Increase`, `Threshold`, `CharaId`, `DefeatCount`, `Cost`, `GimmickCode`, `InternalDuration` and, for `RANDOM_UNIT_COST_REDUCTION_UNTIL_NEXT_DEPLOY`, `UnitCount`, `ReductionCostAdjust` and `ShortenRelocationTimeAdjust`. A few rows in the table list names such as `_enchantScale` and `_enchantDuration`. These are field names of enchant classes that the script picked up, not parameter names.

### Parameter positions of the classes without a preset (analysis 2026-11-09)

`scripts/affector_positions.py` walks the base chain of every creator and behaviour class (234 classes) and writes `work/offline/affector_positions.tsv` (per class) and `work/offline/affector_codes_positions.tsv` (per code row). Static, regex based (**heuristic**), nothing run. All 318 rows now have a result:

| How the positions are known | Rows | Meaning |
|---|---|---|
| Preset (`ParameterMappingKeyNamePresets`) | 159 | Named keys, already listed above |
| `enum Parameter` in the class or a base class | 123 | The enum order is the position order (checked on four classes: the enum names and the `parameters[N]` reads agree) |
| Fixed by the class (`parameterNum`), the 19 `Instant*AffectorData` classes | 18 | The client creates these itself, they are not sent by the server. They hold only a count (1 or 2) and fixed values |
| No parameters read | 18 | Flag-like effects: `SLIP_THROUGH`, `STEALTH_ENEMY`, `EXP_BONUS`, `IGNORE_DEFENSE`, `INVALID_INVINCIBLE`, `STUN_RESISTANCE` and similar |

The enum rows share a few shapes (counts of rows): `ADJUST` 32, `ADJUST, DURATION` 34, `ADJUST, AFFILIATION` 10, `ADJUST, DURATION, AFFILIATION` 7, `ADJUST, CHARA_ID` 6, `DURATION` 5, `ADJUST, DURATION, INTERVAL` 4, `TIMESCALE, DURATION` 3, `TIMESCALE, DURATION, AFFILIATION` 3, `ADJUST, DURATION, ATTRIBUTE` 3, `ADJUST, DURATION, AFFILIATION, SEX` 3, `DISTANCE` 2 (`THRUST_AWAY`, `ATTRACT_UNIT`), and single rows such as `PERCENTAGE, LOWER_LIMIT`, `HEAL_VALUE`, `DAMAGE_VALUE`, `DAMAGE_MULTIPLY`. Meaning: `ADJUST` is the value in permille (`DAMAGE_MULTIPLY_ATTACK` multiplies by `GameConstants.MultiplyPermillage`), `DURATION` is a time (integer), the buff codes with `_DEBUFF` reuse the same class and negate the value.

- **Exact count is enforced (verified in `BattleAffector.IsValidParameterNum`).** If the `parameters` array does not have exactly the expected number of entries, the class logs `Invalid parameterNum` and does not read the values. For the server this means: send exactly as many positional values as the class expects, in the order above.
- **Order inside shared bases:** the base enum comes first (`AdjustAffector`: `ADJUST`), then the derived one (`AdjustInTimeAffector`: `ADJUST`, `DURATION`), then the next (`AdjustInTimeAffiliationAffector`: `ADJUST`, `DURATION`, `AFFILIATION`). Verified for the three by the `parameters[0]`, `[1]`, `[2]` reads.
- **Not verified:** the unit of a value is only visible through the `integerOrDecimal` and `unit` arrays of the start data, not in the classes. The position names of the instant classes are not known (inferred: they follow the matching normal class).

### Meaning for the offline server

- The server only has to send the affector data in the start data. The numbers and codes come from the real game data (skill master data), which is **not in the cache** (unverified: where skill text and values live). A first server version could send skills without affectors (an empty list), but that is untested.
- Two small files in the story data hold skill parameters (`knightmareSkillParamList`, `pilotSkill1ParamList`, `pilotSkill2ParamList`). They were not read.

## Next steps

1. Read `QuestData`, `PlayerData` and the status data classes to document which fields a minimal valid start data needs.
2. Done 2026-11-09: the 281 affector codes grouped into families with their parameter presets, see above. Done 2026-11-09 too: the parameter positions of the classes that name none, see above. Still open: where the skill values come from.
