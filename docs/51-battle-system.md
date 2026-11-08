# Battle system

Date: 2026-11-08. Audience: you and Claude. Related: [Code map](50-code-map.md), [Action responses and battle flow](45-actions-and-battle.md), [Native commands](44-native-commands.md).

**Method:** read-only, from `work/src` (`Zero.Battle*`, `Zero.Unit*`, `Zero.AI.BehaviorTree`). **Nothing was run.** Verified from code unless marked *inferred*. Only the entry points, the state machine, the damage code and the naming structure were read; the 336 affector classes and 262 UI classes are summarised from their names.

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
| `Zero.Battle.UI` | 262 | Unit panels, trap and tower panels, skill palettes, placement, navigation, one-on-one, arena and raid UI |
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

## Next steps

1. Read `QuestData`, `PlayerData` and the status data classes to document which fields a minimal valid start data needs.
2. Group the 281 affector codes into readable families with their parameters.
