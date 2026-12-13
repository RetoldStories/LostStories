# Pilot enforcement

The compose screen (`ComposePilot`) raises a pilot's level with experience items, its trust with trust items, its level cap with limit breaks, and its stats with revisions (awakenings); a pilot can also unlock features and be marked as a favorite. This page records what the game sends and what the server answers, and what our implementation guesses.

Sources: three captures recorded on 2026-12-06 by the user (private): `data/sources/captures/pilot/` (rocket conversions, the costume actions and a KMF color call), `data/sources/captures/level/` (four `card/enforce/experience` calls and one `card/enforce/revision`) and `data/sources/captures/level2/` (24 revisions and 16 experience calls of 12 pilots, 4 limit breaks, and KMF, mission and shop calls; all answered `success`), the web app code (`js/compose/ComposePilot.js` and the views `ComposePilotLevelupView`, `...LimitbreakView`, `...TrustupView`) and the saved master lists `cardList` and `itemList`. **Verified** = seen in the capture or the master data, **inferred** = fits what was seen, **unknown** = guessed.

## What the game sends

| Action | Body | Answer (besides `resultCode` and `currentTime`) |
|---|---|---|
| `card/enforce/experience` | `userCardId`, `useItem` `{EXP, EXP_P, EXP_PP}` (a count each, zero allowed) | `userCardList`, `userItemList`, `enforceResult`; the call that raised a level also had `userTotalChallengeList` (mission progress, see [Missions](51-missions.md)) (verified) |
| `card/enforce/bonds` | `userCardId`, `useItem` `{TRUST_EXP: n}` | the same (read from the code; not captured) |
| `card/enforce/limitBreak` | `userCardId`, `limitBreakType` (`UNIQUE` or `COMMON`) | `userCardList`, `userTotalChallengeList`, and `userCardLimitBreakList` (`UNIQUE`) or `userItemList` (gold, and the common item for `COMMON`); no `enforceResult` (verified) |
| `card/enforce/feature` | `userCardId`, `cardFeatureId` | `userCardList`, `userItemList`, `enforceResult` (inferred) |
| `card/enforce/revision` | `userCardId` | `userCardList`, `userItemList`, `userTotalChallengeList`, `userCardAttributeRankList` when the step has `MASTER_LEVEL_EXP`; no `enforceResult` (verified) |
| `card/addFavorite`, `card/removeFavorite` | `userCardId` | `userCardList` (inferred) |
| `card/archive/view` | `userCardId` | `userCardList` (inferred) |
| `card/disassemble/limitBreak` | `disassembleList` `[{cardId, num}]` | `userCardLimitBreakList` (the rows, at 0 when all were converted) and `userItemList` (the medals) (verified) |
| `card/costume/dressUp` | `userCardId`, `costumeId` | `userCardList` (verified) |
| `chara/addBookmarkCostume`, `chara/removeBookmarkCostume` | `charaId` | `userCharaList` with `bookmarkCostume` true or false (verified) |

An answer carries only the changed rows. Some answers also carry `gameUser` (the player's own experience) and `floatingNotificationList` (a mission was completed or opened); we send the mission fields (see [Missions](51-missions.md)) but leave out `gameUser`, the player's experience. `ComposePilot` does not send the account's pilots again: its page answer holds only the campaign fields, so the game keeps its own copy of the rows.

## Experience and levels (verified)

- One `EXP` gives 100 experience, one `EXP_P` 250 and one `EXP_PP` 600 (the last follows from the experience table of the pilot's rarity: level 38 to 39 of a four-star pilot took 1562, and the pilot went from 1242 to 280 over the level).
- `experience` of the pilot row is the experience inside the current level, and it is set back to 0 at the level cap. The cap is `rarity.maxCardLevelList[lbCount]`.
- A level-up changes `hp`, `nearAttackAdjust`, `farAttackAdjust`, `defenseAdjust` and `strength`. The stats follow the game's own formula, already used for training (`CardUtil.afterParameterCheck`); our values equal the captured ones exactly. `strength` is the client's strength formula, scaled to the card's `strength`; it is within 3 of the captured values (the real server's formula is not known).
- The level bonus (`cardLevelBonus.boostList` of the card) also changes the skills when a level-up passes its level (verified on all 41 captured level-ups of the three captures, 2026-12-06): `CARD_SKILL_LEVEL_UP` with value `"1,1"` adds 1 to `cardSkillLevel1` (`"2,1"` to `cardSkillLevel2`), and `CARD_SKILL_UNLOCK` with value `"2"` sets `cardSkillLocked2` to false (seen twice, at level 60). A revision changes no skill. Training uses the same code, so a pilot that levels in a training room gets its skills too.
- Checked again on 2026-12-07 (capture `news`, private): a four-limit-break pilot raised from level 60 to 64 with 22 `EXP`, 18 `EXP_P` and 9 `EXP_PP`, replayed from its row in the capture of the day before. Every field of our answer equals the real one except `strength` (ours 3,458, real 3,465, 0.2 percent); items and `enforceResult` match. The real answer also carried 7 changed missions (`userTotalChallengeList`). The test is `NewsCapturedExperienceTest` in `tests/test_cards.py`.
- The used items are taken from `userItemList` by the count sent. `enforceResult` was `GOOD` in all 20 experience answers, and only they have it; we always answer `GOOD` (unknown whether others exist).
- `strength`: `training.restat` scales the card's own strength by the stat power of the new level and revision. Measured 2026-12-06 on 1,027 captured pilot rows (all captures and the contribution store): exact for 178 (17%), within 0.5 percent for 637 (62%), within 1 percent for 798 (78%); the mean error is 1.2 percent (signed +0.75 percent, we are a little high) and the worst row is 28 percent off. (The earlier "within 1.6 percent of 44 rows" held only for the first small sample.) The client's formula alone, a scaling by the card's maximum strength and the raw formula were all worse or no better, so the real server's formula is still unknown (it may include skill levels or trust).

## Revision (verified)

- The pilot's `revisionGroup` in `cardList` holds the steps `revision1` to `revision15`. A step costs `needGold` gold and up to three items (`needItemId1`...), and its boosts (`boostCode1`...: `HP`, `FAR_ATTACK_ADJUST`, `COST`, ...) are added to the pilot. The captured step 1 of a four-star pilot cost 3750 gold and 20 `CARD_CRYSTAL_QUEEN_BRONZE`, added 175 hp and 175 far attack, and the answer's rows equal what the master data says; so do all 24 revisions of the second capture (revisions 1 to 15 of 12 pilots, costs and boosts). `revisionClass` is the revision divided by 3, rounded down, plus 1 (all 44 captured rows agree).
- A boost `MASTER_LEVEL_EXP` adds experience to the pilot's attribute rank (`userCardAttributeRankList`, one row per attribute with `level`, `exp` and `nextCardAttributeRank` `{id, exp}`: the next rank and the experience it needs). The capture added 1 to `QUEEN` and the answer's row was level 10, experience 1, next rank 11 needing 3. The experience each rank needs is known only for a few ranks (1 needs 1; 4, 5 and 7 need 2; 9 and 10 need 3); the rest is a guess in `rules/cards.toml`.

## Trust (the game's own table)

The game's trust screen (`ComposePilotTrustupView.js`) counts 50 trust points per `TRUST_EXP` item ("Party Set") and needs 100, 150, 200 and 250 points for ranks 1 to 2, 2 to 3, 3 to 4 and 4 to 5 (700 points, 14 items, from rank 1 to 5). We follow that table (your decision, 2026-12-06: the code over your memory that one item gives one rank): the points fill the pilot's rank and `bondsPoint`, the rank stops at the rarity's `maxBondsLevel`, and only the items the last ranks need are taken. Nobody captured a trust call, so the real server's numbers are unverified; the screen's preview is the best evidence. All captured pilots have `bondsLevel` 1 and `bondsPoint` 0. The rule is in `rules/cards.toml` (`trust_points_per_item`, `trust_rank_points`).

## Limit break (verified) and features (inferred)

- A limit break (four captured, on one pilot) raises `lbCount` by one, up to `rarity.maxLbCount`; the level cap rises with it. It costs `rarity.neededGoldLimitBreakList[lbCount]` gold and either the pilot's own limit break items (`useUniqueLimitBreakNumList[lbCount]` of its `userCardLimitBreakList` row, `UNIQUE`) or the common item of its rarity (`useCommonLimitBreakItemMap`, `COMMON`).
- A feature (`cardFeatureList` of the card, 44 of the 689 pilots have one) is unlocked once for its `cardFeatureItem` (`needGold` and up to three items). The pilot's `unlockedFeatureIdList` gets its id.

## Rocket conversion and costumes (verified)

- The item screen (`ItemTop`, mode `CONVERT`, "アイテム変換") converts a pilot's own limit break items ("rockets", `userCardLimitBreakList`) into `LIMIT_BREAK_MEDAL`: `disassembleNum` of the pilot's rarity medals each (RARE_2: 2, seen twice; RARE_1: 1, fits). The row stays with quantity 0. The same screen converts the KMF counterpart (`knightmareFrameKey/disassemble`, I-067).
- `card/costume/dressUp` sets the pilot's `costumeId` and answers only the pilot row. The captured costume was a `CHARA` costume of the pilot's own character. We refuse a costume of another character, or one the account does not own: a `CHARA` costume needs its `userCostumeList` row, a `CARD` costume the pilot whose default costume it is. The real refusals were not captured; the popup texts are made up.
- The bookmark only sets `bookmarkCostume` on the character's `userCharaList` row.

## Not built
- Anything about what a level, a revision or a trust rank does in a battle: the battle data is the captured one.

Our implementation is `cards.py`; its rules are `rules/cards.toml`; the level and stat formulas are in `training.py`. The tests replay the capture against the real master data.
