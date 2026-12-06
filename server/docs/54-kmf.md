# Knightmare frames

The player's KMFs (knightmare frames) can be carried into the storage and out, dismantled for core luminous, developed from a core, painted, flagged, and have their weapons (the "parts", `userKnightmareFrameCustomizeList`) selected, unlocked and revised. This page records what the captures of 2026-12-06 (`level`, `level2`, `pilot`, and two contributor recordings) and the web app code showed, and what we guessed. The code is `kmf.py`, the tests are `tests/test_kmf.py`. The development skip and receive, the key conversion and the archive view were added the same day from the client code alone (no capture): they are marked below.

## Actions

| Action | Body | What it does | Status |
|---|---|---|---|
| `knightmareFrame/carryIn`, `carryOut` | `userKnightmareFrameIdList` | sets `isInStorage` | **verified**, replayed against the captures |
| `knightmareFrame/dismantle` | `userKnightmareFrameIdList` | each KMF gives one core luminous (`userKnightmareFrameKeyList`, quantity +1 of its kind); the KMF and its parts are deleted | **verified** (key count and deleted ids); a protected KMF is refused (a guess) |
| `knightmareFrame/development/start` | `frameNo`, `knightmareFrameId` | takes one core luminous and the tier's gold (`knightmareFrameTier.needGold`), writes the line with `endAt` = start + `needMinutes` | **verified** (gold, core, line row); the minutes of the master are used, the captured line was 24 hours |
| `knightmareFrame/development/skip` | `frameNo` | finishes the line at once for sakuradite: 5 for each 15 minutes left (whole minutes, rounded up to the quarter hour), at least 5; free sakuradite first (`PRESENTED_MONEY`, `EXTRA_MONEY`, then `MONEY`) | price from the client code, **unverified** |
| `knightmareFrame/development/receive` | `frameNo` | adds the KMF (a second one of a kind already owned too) with all its parts, the first by `sortKey` selected, writes `receivedAt` into the line (the client calls a line with `receivedAt` blank) and counts `KMF_DEVELOPMENT_COUNT` | from the client code, **unverified**; the real row of the new KMF and the line after receiving are guesses |
| `knightmareFrameKey/disassemble` | `disassembleList` of `{knightmareFrameId, num}` | takes `num` core luminous of each KMF and gives the same number of `KMF_COMMON_KEY` | rate 1 from the client code (`itemChangeRate`), **unverified**; the call is not in any capture we have |
| `knightmareFrameCollection/archive/view` | `knightmareFrameId` | `isArchiveNew` off in the archive entry | from the client code, **unverified** |
| `knightmareFrame/color` | `userKnightmareFrameId`, `customColorR/G/B` | takes the items of the KMF's `knightmareFrameColoringRequest` (bottle and spray gun), stores the colour, sets `useCustomColor` | **verified** |
| `knightmareFrame/useColor`, `notUseColor` | `userKnightmareFrameId` | sets `useCustomColor` | read from the client, not captured |
| `knightmareFrame/addFavorite`, `removeFavorite`, `protect`, `unProtect` | `userKnightmareFrameId` | sets `favorite` or `protection` | read from the client, not captured |
| `knightmareFrameCustomize/select` | `userKnightmareFrameCustomizeId` | the part becomes the KMF's selected one, the others are unselected | **verified** |
| `knightmareFrameCustomize/unlock` | `userKnightmareFrameCustomizeId` | takes the gold and items of the part's `knightmareFrameCustomizeUnlock` (48,000 gold and four items for the captured part), clears `locked` | **verified** (costs equal the capture) |
| `knightmareFrameCustomize/enforce/revision` | `userKnightmareFrameCustomizeId` | the next step of the part's `revisionGroup`: its gold and items, its boosts | **verified** on all 20 captured steps (stats, class, skill level), except `strength` |

## Parts and revisions

- A revision step lists up to four boosts (`ATTACK`, `DEFENSE`, `COST`, `BLOCK_NUM`, `KMF_SKILL_LEVEL_UP`). A boost ending in `_ALL` is added to every part of the KMF, the others only to the revised part. With this rule the stats of 719 of 736 captured parts are reproduced; the 17 others differ in `cost` only (a sibling's `COST_ALL` seems to be handled differently; **unverified**).
- `revisionClass` is `revision // 3 + 1` (**verified**). Real rows start at class 1; our seed wrote 0, now 1. The seed also takes `locked` from the master part.
- **`strength` is approximate.** The formula is unknown. We take the part's `strength` from the master and move it toward `maxStrength` by the share of attack and defense growth between the master's `attack`, `defense` and their maxima. Against 757 captured part rows this is exact for 477 (63%), within 5 for 85% and within 10 for 97%; the mean absolute error is 4.0 (0.5 at revision 0, 7.0 above it), the signed mean -0.6, and the worst row is 176 off. A wrong strength only shows in the displayed power value.
- A locked part cannot be selected or revised.

## Missions

The KMF beans of `challenges.py`: `KMF_CUSTOMIZE_OPEN_COUNT` (counted per unlock), `KMF_CUSTOMIZE_REVISION_COUNT` (counted per revision), `COLLECT_KNIGHTMARE_FRAME` (KMFs owned, a state bean) and `KMF_CUSTOMIZE_REVISION_STAGE_COUNT` (KMFs with a part at the revision class in the mission's parameter; **unverified guess**, no capture shows it). `KMF_DEVELOPMENT_COUNT` is counted when a development is received (a guess).

## Not built

- `knightmareFrameCollection/archive` (the other archive call) and anything about the KMF limit of 250 (the client refuses to receive above it; the server does not).
- The archive entry: every KMF we give (gacha, development) gets a `userKnightmareFrameCollectionList` row with `isArchiveNew` true (the captured rows look so); KMFs owned before this work have none.
- The dismantle rewards beyond the one core (**verified** for one KMF of one kind).
