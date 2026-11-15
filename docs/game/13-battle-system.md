# Battle system

Updated 2026-11-10. Audience: you and Claude. Related: [Game code overview](12-game-code.md), [Actions and state updates](../../offline-server/docs/33-actions.md).

Read from `work/src` (`Zero.Battle*`, `Zero.Unit*`). Nothing was run. Verified from code unless marked *inferred* or *heuristic*.

## In short

1. **The client simulates the whole fight** in real time on a map of panels. The server only sends the start data and receives the result.
2. **Damage is simple:** `attack² / (attack + defense)`, then multipliers.
3. **Skills are data.** A skill is a list of affector codes (281 codes, 336 classes) with parameters from the start data.
4. **Enemies use behavior trees** (BehaviorDesigner), chosen per unit by one of 15 AI types.
5. **Rewards are not computed here.** The client reports drops, clear rank and missions. The server turns them into rewards.
6. Modes: `NORMAL`, `ARENA`, `ARENA_DEFENSE_SETTING`, `GUILD_RAID`.

## Flow

- States: `INITIALIZE`, `START`, `LOOP`, `WIN`, `LOSE`, `RETRY`, `INITIALIZE_ERROR`. During `LOOP`, 43 sub-states describe what the player does (placing units, skills, pause, tutorial hints, boss entry).
- Start: parse the start JSON (`QuestBattleStartData` or `ArenaBattleStartData`), build the map, load enemy resources, then report `BattleLoadedData` to the web page.
- Waves come from the quest data (35 event types, parameters in [Battle start format](../../offline-server/docs/35-battle-start-format.md): spawns, boss entries, story scenes, defeat-count triggers, tutorial hints). The whole start data is the server's `battle/start` answer, passed through unchanged; which parts exist locally: [Events, quests and battle data](../server/34-events-and-quests.md#where-the-battle-data-comes-from-verified-from-the-code-2026-11-12).
- Win and lose: destroy the main tower, being invaded, destroy all bosses, plus timed boss variants.
- End: `Retry`, `Retire` or `RetryWeakened`. The result (`QuestBattleResultData` or `ArenaBattleResultData`) goes back to the web page, which posts it to `battle/end`.

## Damage (verified in `DamageComponent.cs`)

- Base damage `attack * attack / (attack + defense)` (integers, 0 when both are 0), then the adjust chain: neutralisation, taken-damage increases, shields, multi-attack factors (capped at 5).
- Hit chance `0.5 + 0.5 * clamp01(accuracy / avoidance)`.
- Critical chance `0.05 * accuracy / avoidance`, unless the attacker always crits.
- Base stats come from the start data, adjusts from affectors during the fight.

## Skills (affectors)

Mapped by script (`cgls code affectors`, `cgls code affectors`), output `work/offline/affector_codes.tsv` and `affector_codes_positions.tsv`. **Heuristic.**

| Family | Codes | Examples |
|---|---|---|
| Stat buffs and debuffs | 39 | `ATTACK_BUFF`, `DEFENSE_DEBUFF`, `HP_MAX_BUFF` |
| Gimmick placement (event specific) | 39 | `GET_GIMMICK_PIZZA`, `GET_GIMMICK_TITAN_MODE` |
| Damage reduction and shields | 37 | `ALL_DAMAGE_REDUCTION`, `SHIELD`, `INVINCIBLE` |
| Control | 28 | `STUN`, `SLOW`, `HASTE`, `SLEEP` |
| Damage increase | 24 | `ALL_TAKEN_DAMAGE_INCREASE`, `INCREASE_ALL_DAMAGE` |
| Cost and timing | 20 | `SORTIE_COST_REDUCTION`, `SHORTEN_RELOCATION_TIME` |
| KMF skill gauge | 19 | `KMF_SKILL_BOOST` |
| Other (movement, blocking, direct damage, healing, stealth, removal, slip damage) | 75 | `THRUST_AWAY`, `DAMAGE_MULTIPLY_ATTACK`, `REGENERATION`, `SLIP_DAMAGE` |

- 101 codes end in `_IN_TIME` (timed), 27 are limited to one affiliation.
- **What the server sends per effect:** a `BattleAffectorData` with `affectorCode`, `affectorTarget` (35 values such as `SELF`, `ALL_ALLIES`), display hints and a **positional** `parameters` array.
- **Parameter order is known for all 318 code rows:** by name presets (159, for example `Adjust`, `Duration`), by an `enum Parameter` in the class (123, for example `ADJUST, DURATION, AFFILIATION`), fixed by the client (18), or no parameters (18). `ADJUST` is in permille.
- **The count must match exactly.** A wrong number of parameters is logged and the values are ignored (verified in `IsValidParameterNum`).
- **Open:** where the real skill values come from. They are not in the cache.

## Battle UI

289 classes in `Zero.Battle.UI*` (unit panels, skill buttons, placement, gauges, popups, arena, raid, tutorial hints). They only display what the battle objects hold, so our server does not depend on them. Only three carry their own text (the retry, retire and trap hint popups, see [Translation plan](20-translation-plan.md)).

## For our server

The server does not need these rules. It sends the start data (pilot and KMF stats, enemies, quest data, affectors) and accepts the result. The account rows (`userCardList`) already hold computed stats such as `hp`, `strength` and `avoidRate`. Whether an empty affector list is accepted is untested.
