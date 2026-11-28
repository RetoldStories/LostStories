# Quests

The quest screens list the main story, side stories and other quest groups by chapter. Each quest is either a story episode (`onlyStory`) or a battle. This page covers the quest rows, the chapter rows, when a quest opens and how a story episode is finished. Battles are covered in [Battles](47-battles.md).

Sources: the client (`js/quest/QuestTop.js`, `MainStoryTop.js`, `SideQuestTop.js`, `RootEntangleTop.js`, `js/event/storyEvent/EventStoryTop.js`) and the captures of 2026-11-14 to 16 (`event1740-battles`: 11 `quest/story/end` answers, 5 `battle/end` answers (one of them opens the next battle), 5 `QuestTop` and 4 `MainStoryTop` answers). **Verified** = read in the code or seen in a capture, **inferred** = what the server must do.

## The pages (verified)

- **`QuestTop`** asks for `user`, `gameUser`, the item, status and challenge lists, `userChapterList`, `userQuestList`, the expedition and daily quest lists and `partList`. The real answer adds `anotherQuestDetailList` (61 entries, the same as the saved master list), `eventList`, `campaignList` and `viewIconList`.
- **`MainStoryTop`** asks for the quest and chapter rows and the master lists it draws the map from (`locationList`, `npcList`, `gimmickList`, cards, KMFs). It reads the page field `firstNavi` (a navigator hint, shown when true) and `currentTime`.
- **Every quest page** (`QuestTop`, `MainStoryTop`, `EventStoryTop`, `DailyQuestTop`, `QuestBackground`, `QuestResult` in the captures) carries `eventList`, `campaignList` and `viewIconList`.
- The client builds the chapter lists from `userChapterList` and fills each chapter with the `userQuestList` rows whose `quest.chapterId` matches. It splits them into story, battle and extra lists by `quest.onlyStory` and `quest.difficulty` (`EXTRA`). It uses `user.partId` to pick the part shown first. **A quest without a row is not shown**, and the client reads the quest and chapter objects without checks.

## Quest rows (verified)

- **One row per quest the account can see**, key `questId`, in `userQuestList`: `questId`, `quest` (the full quest object), `questStatus` (`OPENED`, `CLEARED`), `bestQuestRank` (`NONE` for episodes; `S`, `A`, `B` for battles), `createdAt`, and when cleared `clearedAt`. Battles also have `clearedMission1` to `3` and the reward times. A newly opened row has `isNew: true`, and the cleared row leaves it out.
- **A third status, `CANDIDATE`** (verified in the cache copy of 2026-11-17, extra battles only): the extra battle is shown but locked. It appears once the quest in its `candidateQuestId` is cleared, and becomes `OPENED` once its `requiredQuestId` is cleared too. Its lock text is `openConditionMainExtra`. Example: extra 416201, candidate after 415012, open after 416011 ("5章 live 11クリア").
- **The quest object** is game data: map, waves, enemies, drops, missions, rewards, the story scene (`startStoryNo`), and the open conditions. `offline-server prepare quests` collects them from the web view's cache and from the captures: 4,980 quests (2026-11-17). Main story chapters 1 to 53 have all their battles and episodes.
- **Gaps (2026-11-17):** the server sends a quest object only inside the account's own rows, and an account has rows only for quests it has opened. So our data ends where the captured account's progress ends. That account cleared every battle up to chapter 55 but watched no episode after chapter 53, and episodes open one after another. So of chapter 54 only the first episode is known (12 missing), of chapter 55 none (18), of chapter 56 (opened 2026-11-17) none (1). Extra battles also open one after another, so each chapter's extras end at the first one the account has not cleared: chapters 35, 37, 39, 43 and 44 lack 1 each, chapters 45 to 54 lack 4 each, chapter 55 lacks all 6. Watching those episodes and clearing those extras on the real account would fill the gaps: the page answers that then carry the new rows land in the web cache. **Update 2026-11-18:** the web cache after that day's game start (`local/work/web/webcache-raw/live-2026-11-18`) filled 18 of them: chapter 54 is complete (episodes 2 to 13), chapter 55 has its first episode and first extra, and chapters 43, 44 (1 each) and 45 (2 of 4) gained extras; `offline-server prepare quests` now gives 4,998 quests. Other players' caches can fill the rest, through the contributor package ([Sharing game data](../../docs/introduction/61-sharing-game-data.md), merged with `cgls contrib merge`).

## Chapter rows (verified)

One row per chapter in `userChapterList`, key `chapterId`: `chapter` (the chapter object), `chapterId`, `createdAt`, `maxDamage`. The chapter object has `chapterType` (`MAIN`, `SIDE`, `ENTANGLE`), `partId`, `chapterNo`, `title`, `storyNum`, `battleNum`, `extraBattleNum` and `openDate`. The captured account had all 66 chapters: 56 main, 5 side and 5 entangle. There is no master list of chapters; `offline-server prepare quests` collects them too (`chapters.json`).

## When a quest opens

- **The rule (verified in all 11 captured story ends and the captured battle ends):** a quest opens once the quest in its `requiredQuestId` and, where set, the episode in its `previousOnlyStoryQuestId` are cleared. Battles have both fields as well: a battle waits for the battle before it and for the episode that leads to it. Main story episodes come in runs of one to three between two battles.
- **The answer:** the action that clears a quest answers the cleared row and every row it opens (`OPENED`, `isNew`).
- **Dates (inferred):** quests with an `openDate` in the future stay closed. Extra battles also carry a `schedule`, which the client checks itself.
- **Chapters (inferred):** the captured account already had every chapter, so when the real server adds a chapter row is unknown. Our server adds it with the first quest of the chapter.

## Finishing a story episode (verified)

`POST quest/story/end {questId}` after the episode has played (sent by `MainStoryTop`, `SideQuestTop`, `RootEntangleTop`, `EventStoryTop`). The client sends it only for an episode that is not cleared yet.

- The episode's row becomes `CLEARED` with `clearedAt`; `bestQuestRank` stays `NONE`.
- The first time pays the quest's `rewardOnlyStory` (50 for all 11 captured) as free currency: the `PRESENTED_MONEY` row in `userItemList`.
- The rows it opens are answered with it.
- The real answer also carries the ACP row (`userStatusList`) and three mission lists (`userTotalChallengeList`, `userSideTotalChallengeList`, `userLimitedChallengeList`): the missions that count episodes.

## Our server

Built 2026-11-17 (`src/offline_server/quests.py`, tests in `tests/test_quests.py`), not tested in the game yet.

- **Definitions:** `[content] quests`, the folder made by `offline-server prepare quests` (`quests.json`, `chapters.json`). Without it no quests are opened.
- **Opening:** whenever a page reads `userQuestList` or `userChapterList`, and after each clear, every quest that is due by the rule above gets an `OPENED` row with `isNew`. An extra battle whose `candidateQuestId` is cleared before its requirements gets a `CANDIDATE` row first (`isNew`), which becomes `OPENED` once they are cleared. When it opens, it keeps its `createdAt` and is marked `isNew` again (both guesses: the change was never seen). Checked against the largest quest list in each of the four cache copies (2026-11-17): all 194 to 240 rows of quests with a `candidateQuestId` have the status the rule gives, and the rule adds no row the account did not have. `quest/story/end` refuses a `CANDIDATE` row. **Only main story and daily quests are opened for now** (since 2026-11-28; a daily quest opens down its tiers by `requiredQuestId` and stays `CLEARED`, its daily limit is in [Battles](47-battles.md#daily-quests-verified-in-the-captures-of-2026-11-24-to-28-and-in-jsquestdailyquesttopjs-unless-marked)); side, entangle, event and other quests come with their screens. The chapter row is added with the chapter's first quest. `user.partId` and `chapterId` follow the furthest main story chapter, by `chapterId` (inferred; `chapterNo` is not always a number: chapter 56 is `追`).
- **Rows are stored without the quest and chapter objects**; the server adds them when it answers. A newer `quests.json` shows at once, and the account file stays small. A row whose quest is missing from the definitions is left out of answers, because the client cannot show it.
- **`quest/story/end`:** as above, without the ACP row and the mission lists (no missions yet). An episode that is already cleared changes nothing. A battle, an unknown quest or a quest without a row is refused with an error popup.
- **Pages:** `QuestTop` gets `anotherQuestDetailList` from the saved master list. Every quest page gets `eventList`, `campaignList` and `viewIconList`, empty. `firstNavi` is left out (no hint).
- **Fixed user (your decision, 2026-11-17):** the rule `cleared_up_to` in `rules/fixed-user.toml` names a quest. That quest and every quest it needs, directly or not, start cleared: for 2-22 (`102022`), 87 quests (44 battles, 43 episodes) in chapters 1 and 2. What follows opens by the rule: with 2-22, episode 2章 PHASE 23 and battle 2-21. Seeded battles are cleared with rank `NONE` and no missions (a guess). Battles can be played only where a battle was captured ([Battles](47-battles.md): today 4-24-3 and 4-24-4, `424103` and `424104`), so with 2-22 only the episodes up to the next battle can be watched; a later `cleared_up_to` starts further on (then `cgls-manager user delete`).
- **Checked against the captures (2026-11-17):** all 11 captured story ends replayed on an account with the same cleared quests answer the same rows, statuses, quest objects and field order, and pay 50.
