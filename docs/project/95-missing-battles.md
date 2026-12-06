# Missing battles

This page lists the quests whose battle data (`battle/start` answer) we do not have, so our server refuses to start them (issue [I-034](../../issues/034-battle-data-gaps.md)). It is computed on 2026-12-04, after the contributor import of that day, from `local/work/server/offline/quests/quests.json` (6,472 quests) against `battles.json` (611 quests). Nothing here is verified in the game.

How the list was made (unverified heuristic): a quest counts as a battle when its `questFinishConditionId` is set. Story-only quests (for example `101001` "1章 PHASE 1", no finish condition, no bases) need no battle data and are left out. That gives 4,977 battle quests, of which 571 are covered and 4,406 missing. The other 40 of the 611 covered quests have no finish condition and are not counted.

Entering a battle and retiring is enough to capture a quest ([I-034](../../issues/034-battle-data-gaps.md)). The quest types the server opens today are listed in `quests.OPENED_TYPES` (MAIN and DAILY at least); the other types cannot be started yet even with data, so they are lower priority (unverified, check the code before recording them).

## By type

| Type | Battle quests | Covered | Missing | Missing and playable |
|---|---|---|---|---|
| MAIN | 984 | 863 | 121 | 121 |
| DAILY | 51 | 30 | 21 | 21 |
| EVENT | 182 | 6 | 176 | 0 |
| EVENT_RAID | 219 | 0 | 219 | 0 |
| SIDE | 25 | 0 | 25 | 25 |
| SIDE_CHALLENGE | 70 | 35 | 35 | 35 |
| CHALLENGE | 730 | 34 | 696 | 696 |
| MULTI_FRONT | 335 | 0 | 335 | 0 |
| ENTANGLE | 21 | 0 | 21 | 21 |
| ENTANGLE_CHALLENGE | 113 | 0 | 113 | 113 |
| STRATEGIC_COMMAND | 30 | 0 | 30 | 0 |
| ANOTHER_CHARA | 14 | 0 | 14 | 14 |
| ANOTHER_SIDE | 2 | 0 | 2 | 2 |
| TUTORIAL | 1 | 0 | 1 | 0 (needs a new account, I-022) |
| EXPEDITION | 2,241 | 17 | 2,224 | 0 (probably not battles) |
| Total | 5,018 | 985 | 4,033 | 1,027 |

**Playable filter (2026-12-04, unverified in the game):** a quest with an `eventId` counts as playable only if that event is in `eventList.json` with a `closeDate` after today (the current events 1672, 1720, 1721, 1730, 1740, 1741, 1750, 1751; only 1750 and 1751 are still open, until 2026-12-07). Quests of events in `endEventList.json` or in no list are not playable. Quests without an event (main story, daily, side, challenge, entangle, another story) are assumed permanent; whether the limited entangle challenges and the daily types 501 to 504 are really open is unchecked. Several master lists end on 2026-12-07, so the game may stop that day (unverified). The contributor list [`contrib/missing-battles.md`](../../contrib/missing-battles.md) uses the playable set (refreshed 2026-12-06: 1,027 quests).

## Main story (the first priority)

Chapters 101 to 113 (part 1) and 301 to 303 are complete. In most later chapters only the five EXTRA quests (`x201` to `x205`) are covered; the normal quests `N - 1` to `N - 10` are missing.

| Chapter ids | Chapters | Missing quests | Missing ids |
|---|---|---|---|
| 201 to 204 | part 2, ch. 1 to 4 | 10 each | `20x101` to `20x110` |
| 304 to 315 | part 3, ch. 4 to 15 | 10 each (11 in 310, with its EXTRA `310204`) | `30x101` to `30x110` |
| 401 to 411 | part 4, ch. 1 to 11 | 10 each | `40x101` to `40x110` |
| 412 | part 4 ch. 12 | 14 | `412102` to `412205` (`412101` is covered) |
| 413 to 420 | part 4 | 15 each | `41x101` to `41x205` |
| 421 to 423 | part 4 | 14 each | `42x101` to `42x204` |
| 424 | part 4 | 3 | `424101`, `424102`, `424201` |

## Other types

| Type | Missing ids (prefix = event or chapter) | Note |
|---|---|---|
| DAILY | `501101` to `501103`, `502101` to `502103`, `503101` to `503303` (9), `504101` to `504203` (6) | Coins, pilot and KMF training days; `510` to `519` are covered. Whether these four types are open in the game is unverified. |
| EVENT | `910` (57), `911` (39), `912` (18), `913` (15), `914` (12), `915` (18), `916` (17), `917` (21 more than the 6 covered) | `917001` to `917003` and `917101` to `917103` are covered. |
| EVENT_RAID | `920` (85), `921` (18), `922` (6), `923` (6), `924` (60), `925` (44) | |
| SIDE | `941` to `945`, 5 each | Sparse ids (for example `941001`, `942004`). |
| SIDE_CHALLENGE | `941` (8), `942` (10), `943` (15), `945` (2) | |
| CHALLENGE | `701` to `704`, `711` to `714`, `720` to `724`, `730` to `734`, `740` to `744`, `750`, `751` | 730 quests in 33 groups. |
| MULTI_FRONT | `930` (208), `931` to `937` (127) | |
| ENTANGLE | `961` to `964` (5 each), `966` (1) | |
| ENTANGLE_CHALLENGE | `961` to `964` (28 each), `966` (1) | |
| STRATEGIC_COMMAND | `950001` to `950055` (30) | |
| ANOTHER_CHARA | `801`, `802`, `810`, `811`, `812`, `820`, `821`, `850` | 14 quests. |
| ANOTHER_SIDE | `901001`, `902001` | |
| TUTORIAL | `1000` | Belongs to [I-022](../../issues/022-tutorial.md). |
| EXPEDITION | `600` to `602`, `610` to `616` | 2,234 quests; `615` has 7 ids from 615941. Probably not battles in the sense of `battle/start` (unverified). |

The exact id lists come from the same comparison; rerun it after each import (`cargo manager bootstrap battles`, then compare `quests.json` with `battles.json`).
