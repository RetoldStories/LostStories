# Expeditions

An expedition area is a row of stages (ten or so quests of type `EXPEDITION`) the player fights one after the other with a deck of their own; the pilots' HP carries over from stage to stage, and each stage pays expedition medals and items. The permanent areas have no event; the event areas (side stories) have their own sortie counts and open conditions and are not built. This page records what the captures of 2026-12-06 (area 188, recordings `FinalExpeditionExtra` and `FinalExpeditionExtraFull`, 22 stage battles and one skip) and the web app code showed, and what we guessed. The code is `expedition.py`, the tests are `tests/test_expedition.py`.

## Data

- **Stages:** the quests of type `EXPEDITION` with the area's `areaId` (quests.json), first stage first. Area 188 has 602101 to 602110; each stage requires the one before (`requiredQuestId`) and has `usedAtp` 0, no experience and no drops.
- **Areas:** only 30 area objects exist (the real server embedded them in `userExpeditionAreaList` rows); `cargo manager bootstrap expeditions` collects them into `expedition_areas.json` next to the quests. They are the permanent areas 183 to 188 (the picks `EASY`, `NORMAL`, `HARD`, `VERYHARD` and two `EXTRA`, open 2026-08-20 and 2026-10-07 to 2026-12-07) and the event areas 680 to 687, 734 to 741 and 766 to 773. The quest data has 364 areas; the others (100 and up) have stages but no area object, so they are not offered. The area object has the schedule (`startDate`, `closeDate`), names, a recommended strength in `comment`, and for event areas the open condition texts.
- **Rewards:** the master list `expeditionStageRewardList` (`questId`, `num`, `presentType`, `genericCode`, `itemNum`): per stage two items, for example 45 `EXPEDITION_MEDAL` plus `SKIP_QUEST` or `EXP_P`; the last stage pays 45 medals, 5 `SKIP_QUEST` and 1 `SKIP_TRAINING` (**verified**: the captured skip paid exactly this).

## The account's rows

- **`userExpeditionAreaList`:** `{areaId, area, expeditionAreaStatus, createdAt, startedAt?, clearedAt?}`; the status is `OPENED`, `SORTIE`, `RETURN` (after a retire, a guess) or `CLEAR` (the list of values also has `CANDIDATE`, **unverified** what it is for). The answer carries the area object; we store only the rest. Every permanent area whose schedule is open is made `OPENED` when a page asks for `userExpeditionAreaList` (the quest, expedition and mission pages do), together with a `NOT_PLAYED` row in `userQuestList` for each of its stages. Whether the real server made them in the same way, or opened the harder areas only after the easier ones, is unknown: in the capture 183 to 185 were `OPENED` and 186 and 187 `CLEAR`, so we open all.
- **Stage rows:** `NOT_PLAYED` before the sortie, `OPENED` (the next one to fight), `CLEARED`. A cleared area puts its stages back to `NOT_PLAYED` and keeps their dates (**verified** in the skip answer).
- **Decks:** `EXPEDITION` and `EXPEDITION2` to `EXPEDITION5`, one per deck tab. `deck/save` accepts them. The client forms a missing one from the matching `MAIN` deck itself.
- **The sortie count:** `gameUser.sortieCount` counts the day's sorties from the day (JST) of `gameUser.sortieStartedAt`; `gameUser.maxSortieCount` is the limit (1; the client adds the subscription bonus, we do not). **Verified** in the captured start (`sortieCount` 0 to 1, `sortieStartedAt` set to the time of the call); a new day starts from 0 (client code).

## Actions

| Action | Body | Answer | Status |
|---|---|---|---|
| `expedition/area/start` | `areaId` | `gameUser` (count and start time), the area row as `SORTIE` with `startedAt` | **verified** against the capture |
| `expedition/area/skip` | `areaId` | the area `CLEAR` with `clearedAt` now, all its stages `NOT_PLAYED`, `questPayedRewardInfoList` (the last stage's rewards), the changed `userItemList`, the pilots and KMFs with the HP carry-over ended, and the deleted expedition decks | **verified** against the capture |
| `expedition/area/skipAll` | `areaId` | like skip, but `questPayedRewardInfoList` and the payment cover every stage of the run not cleared yet | a contributor's description (2026-12-06); **unverified**. The client calls it instead of skip for event areas |
| `expedition/area/return` | `areaId` | the area row as `RETURN`, all its stages `NOT_PLAYED`, the pilots and KMFs with the HP carry-over ended, the deleted expedition decks | a contributor's description; **unverified** |

- **Start** is refused when another area is out, when the area is closed, or when the day's sortie is used. It costs one sortie. It opens the first stage if the area has none open. The captured answer has only `gameUser` and the area row; the stage row we add is a guess (the real first stage was `OPENED` by the time of the battle).
- **Skip** needs an area cleared before (`clearedAt` set); it does not use up a sortie (the captured answer has no `gameUser`) and may be called while the area is out. Our answer lists all the pilots and KMFs of the expedition decks and those with carried HP; the real one listed 42 pilots and 12 KMFs.
- **Return** is a retire (a contributor, 2026-12-06): the run is thrown away like a clear but with no payment. The stages go back to `NOT_PLAYED`, the carried HP ends, the expedition decks are deleted (the client removes the `deleted.userDeckList` rows), and the sortie is not given back, so the area needs a new one. The area goes to `RETURN`, the status of the game's list meant for it (your decision; what the real server writes is unknown, and the client treats it like `OPENED`). Your earlier rule, that a return keeps the progress for later, was replaced by this: the contributor's account of the real behaviour wins.
- **Skip all** (a contributor): redo a cleared area, fight a few stages by hand (each pays its rewards), then use the button: it pays the rewards of every stage still left and ends the run. The sortie was spent at the start. The captured plain `skip`, in contrast, paid only the last stage (one medal reward of 45, not ten), so the two differ in the payment.
- **`deleted.userDeckList`** holds the whole deck rows, not the keys: the client reads `deckType` of each entry (**verified** in the skip answer and the client code).

## Stage battles

- **`battle/start`** with `deckType` `EXPEDITION` (to `EXPEDITION5`) and the stage's `questId`. The stage must be `OPENED` or `CLEARED` and its area `SORTIE`. The answer is the usual battle; `playerData.expeditionData` lists every deck pilot with its KMF and, for pilots with carried HP, `hp`, `hpOfDefault` and `hpOfPassiveRise`, and per KMF `kmfSkillPoint` (**verified** against the later starts of a sortie). The enemy waves come from the battle data; the captured recordings cover all of 602101 to 602110.
- **`battle/end`**, retire: nothing changes (`expeditionData` is empty, **verified**). Win:
  1. The stage becomes `CLEARED` and the next stage `OPENED` (**verified**). After the last stage we clear the area in the same way as a skip does, without its payment (a guess: the capture has no clear by battle).
  2. The stage's rewards go straight to the items (`userItemList`), not into `battleResult.rewardList` (which stays empty): **verified** for the stages 602101 to 602109, 45 medals and one item each. We pay them only the first time a stage is cleared in a sortie (a guess).
  3. `battleResult.expeditionData` gives each pilot's `hp`, `hpOfDefault`, `hpOfPassiveRise` and each KMF's `kmfSkillPoint`; they are kept in the pilot rows as `expeditionHp`, `expeditionHpOfDefault`, `expeditionHpOfPassiveRise` and `expeditionDeadFlg` (**verified**: the next answer carries them) and in the KMF row as `skillPoint`. A pilot with 0 HP is marked dead (a guess). The carry-over ends when the area is cleared or skipped; a return keeps it.
  4. The clear row keeps `bestQuestRank` `NONE` and the answer has no rank rewards (**verified**: `clearRank` is `INVALID`).
- **`battle/skip`** is not meant for expedition stages; we did not close it.

## Pages

`ExpeditionTop` answers `isSortie`, `isEventSortie` (always false), `sortieAreaId` and the forced-return flags (`isForcedReturn` when the area that is out has closed; a guess), next to the models and the master lists it asks for (`expeditionStageRewardList`, `npcList`, `gimmickList`). `ExpeditionMap` needs only its models.

## Not built

- Event areas and their own sortie counts (`userEventExpeditionAreaList`), the open conditions of the harder areas, and every area without an area object (100 to 182 and the other 300).
- The subscription's extra sorties (`maxBattlePoint` is 1 for us), the recovery of the sortie count, the forced return of an area that closed while out (the page flag is answered, nothing returns the area).
- The daily mission and notification counts of expedition battles (the capture's `userDailyChallengeList` rows), and the `userDeckLatestList` of the battle start answer.
- `area/return` and `area/skipAll` were never recorded; a recording of them would settle the guesses above. A plain `skip` of an area with stages cleared by hand in the same run is also unrecorded: we pay the last stage only.
