# Battles

A battle is played entirely by the client. The server hands out the battle data with `battle/start`, the client plays it and posts the result to `battle/end`, and the server pays the result. A cleared quest can also be skipped with `battle/skip`. This page covers the three actions, where the battle data comes from and how our server answers. The battle object itself is documented field by field in [Battle start format](35-battle-start-format.md); quest rows and opening are in [Quests](46-quests.md).

Sources: the captures of 2026-11-14 to 16 (`local/work/captures/event1740-battles/`, private): five `battle/start` and `battle/end` pairs (main story `424103`, `424104`; event `917001`, `917002`, `917003`), one more start in `event1740/`, one `battle/skip` of daily quest `517002`. **A contributor's recording of 2026-12-02** (`local/work/contributions/store/captures/storyMissions-e5e3dd06/`, merged and prepared 2026-12-03) adds the starts of the EXTRA quests `422205` (11-5) and `423205` (12-5); both battles were retired at once, so the recording has no result, drops or clear rewards. `battles.json` holds 39 quests since then (checked: the 37 older entries are unchanged, both new ones have their waves, 149 and 158 enemies, skills and affectors, no drops). **Verified** = seen in those answers or read in the client, **inferred** = our server's choice.

## How battles are played (decision of 2026-12-03)

Your decision, 2026-12-03: most battles are skipped, and only a few are played out completely. Battle data from a retired or partial run is enough to open a quest, because `battle/start` carries the waves and the enemies; a cleared quest is normally skipped with `battle/skip`. Only a few quests are played out to the end, to learn the drop rates and rewards ([I-037](../../issues/037-first-clear-rank-reward.md), [I-050](../../issues/050-battle-drop-rates.md)). So a recording without a result or drops (the two EXTRA quests above) is not a gap.

## Where the battle data comes from

The `battle` object has three parts: `questData` (map, waves, enemies), `playerData` (the deck as battle units) and `affiliationData`.

- **`questData` exists only in the server's answers (verified).** The quest object (`userQuestList`) gives the frame (map number, bases, enemy count, the enemy types, missions, rewards, drops), but the waves (which enemy appears where and when) and the enemies' battle values (AI, attack range, target logic, skills, attack interval, move speed) are in no master list, web file or game file. A quest's `questData` is the same on every run except for the drops (verified: `917001` twice). So **only quests with a captured battle can be played** (your decision, 2026-11-18: the others are filled in later, I-034). Today that is 5 quests, 2 of them main story (`424103`, `424104`).
- **`playerData` can be built from the account and the master lists (verified against all six captured starts, 2026-11-18).** A pilot's battle stats are its `userCardList` row (`hp`, attack, accuracy, interval, defence, avoidance, cost, block count, relocation time); a KMF's are its selected part's `userKnightmareFrameCustomizeList` row (attack, defence, cost, block count, target count, skill level). Everything else is nested in `cardList` and `knightmareFrameCustomizeList`: skills with their effects (affectors), attack ranges, target logic (`priority`), transformations, affiliations. The battle lists them flat, each once (`pilotSkillData`, `knightmareSkillData`, `affectorData`, `attackRangeData`, ...), with some fields renamed (`cardSkillId` → `pilotSkillId`, `activateType` → `skillActiveType`, `affiliationTargetType` → `affiliationType`, ...).
- **A pilot flying their own KMF** (the KMF is in the card's `combinationKnightmareFrameIdList`): every skill of both is one level higher than the rows say, and `getInDedicatedKnightmareFrame` is true (verified, 8 pairs).
- **Feature skills** of a pilot are the unlocked ones (`unlockedFeatureIdList` → `cardFeatureList`), listed once per pilot in `pilotFeatureSkillData` (verified).
- **Extra skill effects** (`pilotSkillId3` to `5`) belong to skill 1 or 2: `pilotSkillParentIndexN` is the one with the same name (verified for all but one: the real server gives card 103046's fifth effect parent 1 although its name is skill 2's).
- **Known gaps (2026-11-18):** one weapon-change skill (`556311`, Phantom Joker's second form) is in no master list, so its transformation is sent without a skill; one skill effect lacks `affector6ExcludeAffectorCodeGroupId`; the two battles that ship with the game have no `retryWeakenedData`.
- **`affiliationData`** is the same list in every answer; it is kept from the captures.

## `battle/start` (verified)

Request: `questId`, `deckType`, `userCardIdList`, `userKnightmareFrameIdList` (pilots and KMFs in slot order). Answer: `battle`, the deck's `userCardList` and `userKnightmareFrameList` rows, the quest's `userQuestList` row and `userQuestResultId`, an id the client sends back with `battle/end`.

- **Nothing is charged at the start.**
- **The drops of the run are decided here.** An enemy that carries a drop gets a random `dropId` (12 to 16 letters and digits) on its wave event. About one enemy in three carried one (14 of 38, 14 of 51, 7 of 21, 11 of 30). What can drop is in the quest object (`uniqueQuestDropRewardList`, with a `MISS` entry); the rates are not sent (I-050).

## `battle/end` (verified)

Request: `userQuestResultId` and `battleResult` (`result`, `isAchieveMission1` to `3`, `dropIdList`, `clearRank`, `defeatCount`, `battleResultDetailData` with damage per pilot and `maxDamage`, ...). Answer: `battleResult` as sent, with `rewardList` (one `{type, code, num}` per collected `dropId`) after `dropIdList`, and the changed rows: `gameUser`, `userCardList`, `userStatusList`, `userItemList`, `userQuestList`, the mission lists, and `userChapterList` on a chapter's first clear.

- **Stamina:** the quest's `usedAtp` (main story 11 to 23, event 7), charged here.
- **Player experience:** `playerExp` (event 3, main story 80).
- **Pilots:** bond points rose by 3 with `bondsExp` 1, for pilots below the highest bond level; experience did not change (their levels were capped).
- **First clear:** the row becomes `CLEARED` with `bestQuestRank`, `clearedMission1` to `3`, `rewardBReceivedAt`, `rewardAReceivedAt`, `rewardSReceivedAt`, `rewardMissionCompleteReceivedAt`, `clearedAt`. It paid `rewardS` + `rewardA` + `rewardB` (60 + 40 + 100) as free currency and the quest's `questMissionCompleteItemNum` of `questMissionCompleteItemId` (2 `LIMIT_BREAK_RANK_3`). The quests it opens are answered too.
- **The chapter row** carries `maxDamage`, the best damage of one unit.
- **Replays** pay only the drops (and experience).
- The result page (`QuestResult`) answers no data: the client keeps the result itself.

## The weakened retry (client verified, charge a guess)

After a loss the client offers a plain retry (free, unlimited, in the client only: your experience and the code agree) and, on **main story quests at NORMAL difficulty only**, a weakened retry that gives the enemies 10 percent of their HP (`QuestEnemyTeam`). After a weakened retry, the client offers "stay easy" retries at no cost. The client sends no request when a retry is confirmed.

- **`battle/start` carries `playerData.retryWeakenedData`** (verified in six captured starts): `retryItemTotalNum` (the account's `RETRY_KEY`, 16), `retryItemConsumptionNum` (1), `moneyTotalNum` (paid `MONEY`, 10), `presentMoneyTotalNum` (`PRESENTED_MONEY` plus `EXTRA_MONEY`, e.g. 44,320 + 2,300 = 46,620) and `consumptionNum` (50). The client offers the weakened retry for 1 retry item if it has one, else for 50 Sakuradite if free plus paid is enough, else says it cannot retry (`LoseLayer.cs`).
- **The charge** was never captured: the only trace the server gets is `battleResult.isRetryWeakened` in `battle/end` (false in all captured ends), so it is probably taken there (inferred).

## `battle/skip` (verified)

Request: `questId`, `deckType`, the deck, `usedDailyQuestDropBoostItem`. No battle: it costs one `SKIP_QUEST` and the quest's stamina, rolls the drops directly and answers `battleResult` (`result` `WIN`, missions false, `clearRank` `INVALID`, `dropIdList`, `rewardList`). With the boost, one `DAILY_QUEST_DROP_BOOST` is used and every drop counts double (11 drops of 2). Seen only for a daily quest.

## Our server

Built 2026-11-18 (`src/offline_server/battles.py`, `battle_data.py`; tests in `tests/test_battles.py`), not tested in the game yet.

- **Data:** `offline-server prepare battles` collects the captured `questData` per quest (drops removed) and `affiliationData` into `[content] battles` (`battles.json`). A quest without one is refused with an error popup ("このバトルは準備中です。").
- **Which quests:** a battle of an opened type (main story for now, as in [Quests](46-quests.md)) with an `OPENED` or `CLEARED` row.
- **`battle/start`:** builds `playerData` as above and answers like the real server. The run (drops, deck, quest) is stored with the account until `battle/end`; only one run is open at a time, so a new start drops an unfinished one (inferred). The start is refused when stamina is below `usedAtp` (inferred: the real server charges at the end and its check is unknown).
- **Drops** (`rules/battle.toml`; I-050, handed to humans): each enemy carries a drop with probability `drop_chance` (333 per mille), the item picked with equal weight from `uniqueQuestDropRewardList` without `MISS` (both guesses).
- **`battle/end` on a win:** pays the collected drops (each id once, unknown ids nothing), charges `usedAtp`, adds `playerExp` (a rank-up by `levelList` raises `MAX_ACP` by the new ranks' `acp` and refills stamina: inferred from the help text), `cardExp` with training's level table, and bond points `bondsExp` × `bonds_factor` (3) below the highest bond level (bond levels do not rise: their table is unknown). The rank rewards are paid once each: a later clear with a better rank pays the ones still missing (inferred), the mission reward once all three missions are done, possibly over several runs (inferred). The quest row and chapter `maxDamage` follow; the quests it opens are opened.
- **The weakened retry** (2026-11-19, your decision; not tried in the game yet): `battle/start` sends `retryWeakenedData` from the account's items; `battle/end` with `isRetryWeakened` true takes one `RETRY_KEY`, or else 50 Sakuradite (`PRESENTED_MONEY`, then `EXTRA_MONEY`, then `MONEY`), once, also if the retried run was lost again; refused if the account cannot pay. The costs and the item are in `rules/battle.toml`. Rewards stay as for any run (a guess). Verification: I-056.
- **`battle/end` on a loss or retire:** nothing is paid or charged (the in-game help: spent stamina is returned). `returnStaminaOnFail` (event quests: 3) is not used; its meaning is unknown.
- **`battle/skip`:** only for a cleared quest (inferred), with the skip item, the boost from `rules/battle.toml`; experience as for a win. `userDailyQuestList` is not built (no daily quests yet).
- **Not built:** the mission lists in the answers (no missions yet), event, daily and challenge battles, arena, `battle/navi/start` and the event variants.
- **Checked (2026-11-18):** `playerData` built from the captured account's rows equals the real one in all five captured starts except the gaps above (a test, skipped where the captures are missing). A start and a won end of `424103` on the fixed account with the real data: 38 enemies, 10 drops, rank A paid 140, stamina 50 → 27, the next quests opened.
