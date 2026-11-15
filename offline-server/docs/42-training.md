# Training

Started 2026-11-15. Audience: whoever builds or rewrites the server. What the training screen (`TrainingTop`, "訓練") expects from the server, read from the web app (`js/training/TrainingTop.js`, `js/view/training/*`, `template/training/*`, `js/util/CardUtil.js`) and from two captures ([Web files and request log](../../docs/server/36-web-files-and-requests.md#capturing-the-games-traffic-2026-11-14)): the `MyPage` answer of 2026-11-14, and **`work/captures/training1.flows` of 2026-11-15** (private), which holds the training page, three `start`, three `immediate` and three `complete` calls with 1, 3 and 12 hours (requests and answers split into `work/captures/training1/`). **Verified** = read in the code or seen in a capture, **inferred** = what the server must do because neither shows the rule, **unknown** = not seen.

## In short

- The player puts up to five pilots (cards) into a **room** for a fixed time, then collects. The cards gain experience. Rooms have bonus levels that multiply the gain.
- **All room data comes from the server**, embedded in each `userTrainingList` row as `trainingRoom`. The client has no master list for rooms. The capture holds the definitions of rooms 1 to 3 (verified).
- The result screen computes the experience shown from the cards **before** (a copy the client keeps) and **after** (the `userCardList` rows in the answer). So the server only has to send the new card rows (verified).
- **Experience per card = 100 × hours × result factor** (GOOD 1, GREAT 1.5), the same for every rarity (verified on 15 cards, 2026-11-15). The room's bonus factors multiply in as well (inferred: they were all 1.0 in the capture; the result screen multiplies them the same way).

## Rooms

One row per room and account, key `trainingRoomId` (verified). The real answer of 2026-11-14 had rows for rooms 1, 2 and 3; room 3's `createdAt` equals the answer's `currentTime`, so **the real server creates missing rows when the page is read** (inferred).

| Room | Opens (text of `openConditionGroupList`) | `openConditionGroupId` |
|---|---|---|
| 1 | メインストーリー 2 - 22 クリア (main story 2-22 cleared) | 105 |
| 2 | プレイヤーランク20 (player rank 20) | 107 |
| 3 | プレイヤーランク40 (player rank 40) | 108 |

The client loops room notifications over ids 1 to 4 (`immediateAll`), so a fourth room may exist (unverified). The open check itself is not in the client: it only shows the text when a locked room is tapped. The server decides and sends `status`.

`trainingRoom` (the same for rooms 1 to 3 except id, `openConditionGroup*` and `sortKey`, verified):

| Field | Content |
|---|---|
| `trainingReward` | `trainingRewardExp` 100, and three item drops: `EXP` (rate 500), `EXP_P` (400), `EXP_PP` (200), each 1 item. Meaning of the rate unknown (per mille?) |
| `trainingReinforcements` | 55 rows: for `ATTRIBUTE` and `RARE_ONE` to `RARE_FOUR`, levels 0 to 10, each with `trainingCorrectionValue` (1.0 at level 0, then 1.1, 1.2, ...) and the material for the next level (`TRAINING_NOTE_TYPE_BRONZE`, `_SILVER`, ...) |

## Row fields and states

| Field | Meaning |
|---|---|
| `status` | `NOT_OPENED` (locked, shown greyed), `TRAINING` (running), `IMMEDIATE` (finished early), `COMPLETION` (collected) (verified). Anything but `TRAINING`, `IMMEDIATE` and `NOT_OPENED` shows as **waiting** (free) |
| `opened` | `false` while locked |
| `userCardId1` to `5` | The pilots. **Kept after collecting**, so "train again" (`allRoomReTrain`) can restart with the same pilots and `timeType` (verified) |
| `timeType` | `ONE_HOUR`, `THREE_HOUR`, `SIX_HOUR`, `NINE_HOUR`, `TWELVE_HOUR` (verified) |
| `startedAt`, `scheduledCompletionTime`, `receivedAt` | Times. A `TRAINING` room shows as complete once the page's `currentTime` passes `scheduledCompletionTime` (verified) |
| `completionStatus` | `GOOD`, `GREAT`, `EXCELLENT`: multiplies the experience by 1, 1.5, 3 (verified for GOOD and GREAT). **Drawn when collecting**, not at start: the `start` and `immediate` answers still carry the previous value (verified). Odds unknown: the capture had GOOD, GREAT, GOOD |
| `rarityBonus1Lv` to `4Lv`, `pilotTypeBonusKing` ... `Star` | Bonus levels of the room. A card's bonus = correction for its rarity level × correction for its type level (verified, result screen) |
| `payedRewardCodeList` | `[]` while training. After collecting: the item drops, e.g. `{rewardCode: "ITEM_EXP_P_7", presentType: "ITEM", genericCode: "EXP_P", num: 7, present: {presentType, quantity, itemId, displayName}, empty: false}` (verified). Cleared by the next `start` |

## Actions

All under `POST /api/training/<name>` ([Actions](33-actions.md)). Every answer is merged with `setResponseStorage`.

| Action | Body | What the client reads from the answer |
|---|---|---|
| `start` | `trainingRoomId`, `trainingTimeType`, `userCardIdList` (1 to 5 ids) | `userTrainingList[0].scheduledCompletionTime` (for a local notification), `currentTime`. Real answer: only the room's whole row (with `trainingRoom`): `status` `TRAINING`, `startedAt` now, `scheduledCompletionTime` = start + hours, `receivedAt` and `completionStatus` left from before (verified) |
| `complete` | `trainingRoomId` | The result screen: `userTrainingList` (the collected row: `status` `COMPLETION`, `receivedAt` now, new `completionStatus`, `payedRewardCodeList`), the five whole `userCardList` rows, the changed `userItemList` rows (verified). The real answer also had `userTotalChallengeList` (mission progress) and once an unchanged `gameUser` |
| `completeAll` | `{}` | The same, for every finished room (not captured) |
| `immediate` | `trainingRoomId` | `status` `IMMEDIATE`, times unchanged. Costs **one `SKIP_TRAINING` item** whatever the hours (57, 56, 55 in the capture), answered as that `userItemList` row (verified) |
| `immediateAll` | `{}` | The same for all running rooms (not captured) |
| `reset` | `trainingRoomId` | Clears the room's pilots |
| `rarityBonusLvUp` | `trainingRoomId`, `rarity` | Raises a rarity bonus level, costs training notes |
| `pilotBonusLvUp` | `trainingRoomId`, `attribute` | Raises a pilot type bonus level, costs training notes |

**Item drops** go straight into `userItemList`: `quantity` is raised; the rows have `itemId`, `environmentId` (`COMMON`), `quantity`, `total`, `createdAt` (verified). Counts seen: 1 h: `EXP` 1, `EXP_PP` 1; 3 h: `EXP` 3; 12 h: `EXP` 8, `EXP_P` 7, `EXP_PP` 1. That fits one roll per hour and item with the room's `dropRate` per mille (500, 400, 200) (inferred, three samples only).

**Still unknown:** the odds of GREAT and EXCELLENT, the exact drop rule, the `completeAll` and `immediateAll` answers (assumed to be the single answers for several rooms), `reset`, and the bonus level-ups (their material costs are in `trainingReinforcements`).

## Card levels and stats

- **`experience` counts within the current level**, not in total (verified). Total experience = `expArr[rarity][level - 1] + experience`; level L needs `expArr[rarity][L] - expArr[rarity][L - 1]`. `expArr` (`RARE_1` to `RARE_4`, 99 levels each) exists only in the client, in `js/util/CardUtil.js` (verified). The level is capped at `card.rarity.maxCardLevelList[lbCount]`; what happens to experience at the cap is unknown.
- **Stats are recomputed after a level-up** and sent in the card row. `CardUtil.afterParameterCheck` gives them exactly (verified on all 139 cards of the capture): with `f = (level - 1) / 98 × 2.3`, `hp = base + base × 10f × 10 × growth.HP / 100`, the same for `defenseAdjust` (`DEF`), `nearAttackAdjust` (`NEAR`) and `farAttackAdjust` (`FAR`), each floored, plus the boosts of `revisionGroup` (up to the card's `revision`) and of `cardLevelBonus.boostList` (up to its level). `growth` is a table of 9 `growthType`s in `CardUtil.js`. Cost, intervals and relocation time go down by their boosts, the other stats up.
- **`strength` cannot be reproduced exactly.** At level 1 it equals the master's `strength` (71 of 71). The only client formula (`P` in `js/deck/DeckFormation.js`, for navi decks) matches no captured card. Approximation: master `strength` × P(stats now) / P(stats at level 1), with P computed without rounding: exact or within 1% for 62 of 68 levelled cards, off by up to 16% for cards with many revisions (inferred, 2026-11-15). Strength is shown and sorted by; nothing in a battle reads it.

## Our server

## Bonus level-ups

Every room has its own bonus levels, 0 to 10, in two groups (verified, `TrainingRoomStatusView.js` and the room data):

- **By rarity** (`rarityBonus1Lv` to `4Lv`): for pilots of ★1 to ★4. A card uses the level of its rarity (`card.rarity.rarityNum`) and the row of its `bonusReinforcementType` (`RARE_ONE` ... `RARE_FOUR`).
- **By pilot type** (`pilotTypeBonusKnight`, `Rook`, `Bishop`, `Queen`, `King`, `Star`; shown as 突撃, 守護, 修理, 殲滅, 策略, 特殊): for pilots of that `attribute`, all using the `ATTRIBUTE` rows.

A pilot's training experience is multiplied by both factors: level 0 gives ×1.0, each level adds 0.1, level 10 gives ×2.0. So at the top, a pilot gains up to 4 times as much (2.0 × 2.0), before the result factor.

Each level costs **training notes** (items), named in the row of the **next** level:

| Next level | Pilot type (all) | ★1 | ★2 | ★3 and ★4 |
|---|---|---|---|---|
| 1, 2, 3 | 30, 50, 80 `TRAINING_NOTE_TYPE_BRONZE` | 10, 15, 25 `TRAINING_NOTE_RARITY_BRONZE` | 20, 25, 40 | 30, 50, 80 |
| 4, 5, 6 | 30, 50, 80 `..._TYPE_SILVER` | 10, 15, 25 `..._RARITY_SILVER` | 20, 25, 40 | 30, 50, 80 |
| 7, 8, 9, 10 | 30, 50, 80, 130 `..._TYPE_GOLD` | 10, 15, 25, 40 `..._RARITY_GOLD` | 20, 25, 40, 65 | 30, 50, 80, 130 |

The client lights a bonus button (`canEnhance`) when the account holds enough of every material for the next level, and shows "maximum reached" when there is no next row. It sends `rarityBonusLvUp {trainingRoomId, rarity: "RARE_ONE"...}` or `pilotBonusLvUp {trainingRoomId, attribute: "KNIGHT"...}` and merges the answer (the room row, the changed item rows; inferred, not captured).

## Our server

Built 2026-11-15 (`src/offline_server/training.py`, tests in `tests/test_training.py`). **Works in the VM** (2026-11-15): page, `start`, `immediate`, `complete`, `completeAll`, `rarityBonusLvUp`, `pilotBonusLvUp`, `immediateAll`, no errors in the game. Not yet tried in the game: `reset`.

- **Data:** `cgls server training-data` writes `work/offline/training.json` with the room objects from the split captures and `expArr` and the growth table from `CardUtil.js`; `[content] training` points to it. Without it no rooms are offered.
- **Rooms:** rows are made and unlocked whenever a page reads `userTrainingList` (as the real server does). Conditions: room 1 quest `102022` (main story 2-22) `CLEARED`, room 2 rank 20, room 3 rank 40 (your decision, 2026-11-15: the real conditions). An open room that never trained gets `status` `OPENED` (a guess; any status but the four known ones shows as free).
- **All 8 actions:** `start`, `immediate`, `immediateAll`, `complete`, `completeAll`, `reset`, `rarityBonusLvUp`, `pilotBonusLvUp`, with the rules above. Errors (locked room, room busy, too few items, training not finished) answer a popup and leave the account unchanged.
- **Guesses:** result odds GOOD 70, GREAT 25, EXCELLENT 5 (%); item drops one roll per hour and item; at the level cap the experience is set to 0.
- **Checked against the capture:** replaying the three captured trainings through our leveling gives the same level, experience and stats for all 15 cards; strength differs by 1 to 3 on the 8 cards that levelled.
- **Fixed user:** rank 20 and quest `102022` cleared, so rooms 1 and 2 open and room 3 stays locked; 10 `SKIP_TRAINING`, 50 each of the bronze type and rarity notes.
