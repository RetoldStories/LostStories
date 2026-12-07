# Missing battles

This page lists the quests whose battle data (`battle/start` answer) we do not have, so our server refuses to start them (issue [I-034](../../issues/034-battle-data-gaps.md)). It is computed on 2026-12-07, after the contributor import of that day, from `local/work/server/offline/quests/quests.json` (6,473 quests) against `battles.json` (1,348 quests). Nothing here is verified in the game.

How the list was made (unverified heuristic): a quest counts as a battle when its `questFinishConditionId` is set. Story-only quests (for example `101001` "1章 PHASE 1", no finish condition, no bases) need no battle data and are left out. That gives 4,977 battle quests, of which 571 are covered and 4,406 missing. The other 40 of the 611 covered quests have no finish condition and are not counted.

Entering a battle and retiring is enough to capture a quest ([I-034](../../issues/034-battle-data-gaps.md)). The quest types the server opens today are listed in `quests.OPENED_TYPES` (MAIN and DAILY at least); the other types cannot be started yet even with data, so they are lower priority (unverified, check the code before recording them).

## By type

| Type | Battle quests | Covered | Missing | Missing and playable |
|---|---|---|---|---|
| MAIN | 984 | 984 | 0 | 0 |
| DAILY | 51 | 30 | 21 | 21 |
| EVENT | 182 | 6 | 176 | 0 |
| EVENT_RAID | 219 | 0 | 219 | 0 |
| SIDE | 25 | 25 | 0 | 0 |
| SIDE_CHALLENGE | 70 | 68 | 2 | 2 |
| CHALLENGE | 730 | 56 | 674 | 674 |
| MULTI_FRONT | 335 | 0 | 335 | 0 |
| ENTANGLE | 21 | 21 | 0 | 0 |
| ENTANGLE_CHALLENGE | 113 | 113 | 0 | 0 |
| STRATEGIC_COMMAND | 30 | 0 | 30 | 0 |
| ANOTHER_CHARA | 14 | 11 | 3 | 3 |
| ANOTHER_SIDE | 2 | 0 | 2 | 2 |
| TUTORIAL | 1 | 0 | 1 | 0 (needs a new account, I-022) |
| EXPEDITION | 2,241 | 34 | 2,207 | 0 (probably not battles) |
| Total | 5,018 | 1,348 | 3,670 | 681 |

**Playable filter (2026-12-04, unverified in the game):** a quest with an `eventId` counts as playable only if that event is in `eventList.json` with a `closeDate` after today (the current events 1672, 1720, 1721, 1730, 1740, 1741, 1750, 1751; only 1750 and 1751 are still open, until 2026-12-07). Quests of events in `endEventList.json` or in no list are not playable. Quests without an event (main story, daily, side, challenge, entangle, another story) are assumed permanent; whether the limited entangle challenges and the daily types 501 to 504 are really open is unchecked. Several master lists end on 2026-12-07, so the game may stop that day (unverified). The contributor list [`contrib/missing-battles.md`](../../contrib/missing-battles.md) uses the playable set (refreshed 2026-12-07: 681 quests).

## Main story (the first priority)

Complete since the second import of 2026-12-06: all 984 main story quests are covered.

## Other types

| Type | Missing ids (prefix = event or chapter) | Note |
|---|---|---|
| DAILY | `501101` to `501103`, `502101` to `502103`, `503101` to `503303` (9), `504101` to `504203` (6) | Coins, pilot and KMF training days; `510` to `519` are covered. Whether these four types are open in the game is unverified. |
| EVENT | `910` (57), `911` (39), `912` (18), `913` (15), `914` (12), `915` (18), `916` (17), `917` (21 more than the 6 covered) | `917001` to `917003` and `917101` to `917103` are covered. |
| EVENT_RAID | `920` (85), `921` (18), `922` (6), `923` (6), `924` (60), `925` (44) | |
| SIDE | none | All 25 covered. |
| SIDE_CHALLENGE | `945101`, `945102` | `941107` is covered since 2026-12-07. |
| CHALLENGE | `701` to `704`, `711` to `714`, `720` to `724`, `730` to `734`, `740` to `744`, `750`, `751` | 730 quests in 33 groups. |
| MULTI_FRONT | `930` (208), `931` to `937` (127) | |
| ENTANGLE | none | All 21 covered. |
| ENTANGLE_CHALLENGE | none | All 113 covered. |
| STRATEGIC_COMMAND | `950001` to `950055` (30) | |
| ANOTHER_CHARA | `801001`, `802001`, `810212` | 11 of 14 covered. |
| ANOTHER_SIDE | `901001`, `902001` | |
| TUTORIAL | `1000` | Belongs to [I-022](../../issues/022-tutorial.md). |
| EXPEDITION | `600` to `602`, `610` to `616` | 2,234 quests; `615` has 7 ids from 615941. Probably not battles in the sense of `battle/start` (unverified). |

The exact id lists come from the same comparison; rerun it after each import (`cargo manager bootstrap battles`, then compare `quests.json` with `battles.json`).
