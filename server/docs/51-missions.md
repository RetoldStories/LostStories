# Missions

The mission screen (`MissionTop`) lists the player's goals with rewards in seven lists: daily, weekly, total (the permanent ones), beginner, limited (events), side and entangle (quest types). A mission counts one kind of event, its `bean`, and pays a reward once when it is cleared and received. This page records what the game sends and what the server answers, and what our implementation guesses.

Sources: the captures of 2026-12-06 (private): `data/sources/captures/pilot/` (`061` the page `MissionTop` with 1,017 missions and a real account's progress, `057` and `058` two limit breaks, one of which cleared a mission, `062` `challenge/receive/all`), `data/sources/captures/level2/` (24 revisions and 16 experience calls with the counts they changed), the web app code (`js/mission/MissionTop.js`, `js/system/apiPathMapping.js`) and the saved master lists `challengeGroupList` and `limitedChallengeGroupList`. **Verified** = seen in a capture, **inferred** = fits what was seen, **unknown** = guessed.

## What the game sends

| Action | Body | Answer (besides `resultCode` and `currentTime`) |
|---|---|---|
| `challenge/<list>/receive` | `challengeId` | the changed row of the list, `userItemList` (the reward), `results` (verified for `total` only through `receive/all`; the body is read from the code) |
| `challenge/<list>/receive/all` | none | the same for every cleared mission of the list |
| `challenge/receive/all` | `{}` | the same for every list but the limited one (inferred: the limited missions have their own all button) |

`<list>` is `daily`, `weekly`, `total`, `beginner`, `limited`, `side/total` or `entangle/total` (`apiPathMapping.js`). `results` has one entry per paid mission (verified): `toUserId`, `instanceId`, `presentType`, `quantity`, `itemId`, `presentDate`, `reversePresentDate`, `expiredAt`, `presentComment` (the mission's `rewardComment`), `originType` `CHALLENGE`, `createdAt` and `ttl`. The ids derive from the time: `reversePresentDate` is the largest 64-bit number minus the seconds since 1970, `ttl` is those seconds plus 90 days, `expiredAt` is 90 days later at 23:59:59, and `instanceId` is the seconds and the nanoseconds followed by eight zeros; our answer equals the captured one in all of them. The reward goes straight into the account, not into the present box (the answer's `userItemList` already holds it).

The page `MissionTop` asks for the seven `user...ChallengeList` models and the two group lists, and the answer carries `weeklyChallengeCloseAt`: the end of the week, Sunday 23:59:59 (verified once, on a Sunday).

## Rows and definitions

A row is `challengeId`, `clearedCount`, and `clearedAt` and `receivedAt` once they happened; the answer adds the whole mission as `challenge`: `bean`, `parameter` (what the bean is about, for example a level), `count` (needed), `requiredChallengeId` (the mission before it in a chain), the reward (`presentType` `ITEM`, `CARD` or `KMF`, `genericCode`, `itemNum`), `rewardComment`, `displayName` and the list's group. The missions are game data the server sends in its answers; the master lists hold only their groups. `offline-server prepare challenges` collects every mission seen in the cache copies and captures into `challenges.json` next to the quests (1,698 total missions on 2026-12-06; the ids repeat across the lists, so they are kept by list). Missions nobody saw are missing.

A mission is cleared when `clearedCount` reaches `count`. Clearing one opens the missions that name it in `requiredChallengeId` (verified: the capture shows the opening in the same answer, with the notification "解放" before the reward is received). An opened mission starts at the count of the one before it for a counter (verified: the 190th revision mission appeared at 180).

## What the beans count (verified on level2 and pilot)

- **Counters**: `CARD_REVISION_TIMES_COUNT` and `CARD_LIMIT_BREAK_TIMES_COUNT` add one per revision or limit break.
- **State beans** measure the account, with `parameter` as the level: `CARD_LEVEL_UP_COUNT` the pilots at that level or more, `CARD_REVISION_COUNT` the pilots at that revision or more, `BONDS_LEVEL_UP_COUNT` the pilots at that trust rank or more, `COLLECT_CARD` the different pilots owned, `USER_RANK` the player's rank, and `PILOT_TYPE_RANK_<TYPE>_COUNT` the rank of one pilot type (`KING` 策略, `QUEEN` 殲滅, `ROOK` 守護, `BISHOP` 修理, `KNIGHT` 突撃, `STAR` 特殊; the rows of `userCardAttributeRankList`, 1 without a row).
- `CLEAR_TOTAL_CHALLENGE_COUNT`, `CLEAR_BEGINNER_CHALLENGE_COUNT`, `CLEAR_DAILY_CHALLENGE_COUNT` and `CLEAR_WEEKLY_CHALLENGE_COUNT` are the number of missions cleared in their own list.
- A count never goes down and never exceeds the mission's `count`.

## The beans of quests, battles and the daily and weekly lists (2026-12-06)

- **Verified on the captures** (`data/sources/captures/battle*`, 104 `battle/end` calls): the enemies defeated, `defeatCount` of the request, are added to `DEFEAT_DAILY_COUNT` and `DEFEAT_WEEKLY_COUNT`. The daily mission of 150 enemies read 38, 88, 104, 142 and 150 after battles of 38, 50, 16, 38 and 50 enemies; the weekly one of 500 was cleared the same way (`tests/test_challenges.py` replays these numbers). The answers hold only the rows that changed, and a daily quest clear raised `DAILY_QUEST_DAILY_COUNT` and `DAILY_QUEST_WEEKLY_COUNT` by one (the weekly chain 3, 6, 9, 12 followed).
- **Counters** (inferred from their names): `QUEST_COUNT` one per main story clear, `DAILY_QUEST_COUNT` and the daily and weekly variants one per daily quest clear (also when skipped), `CHALLENGE_QUEST_WEEKLY_COUNT` one per challenge quest, `STAGE_WEEKLY_COUNT` one per expedition stage, `GACHA_COUNT` one per pulled pilot (a guess: whether a ten-pull counts 1 or 10 was never seen), `CHANGE_HOME_CHARACTER` one per menu pilot change.
- **State beans** (read from `userQuestList`): `QUEST_CLEARED` (the quest in `parameter` is cleared), `EITHER_QUEST_CLEARED` (any of the comma list), `CHAPTER_MISSION_CLEARED` (the stars, `clearedMission1` to `3`, won in the chapter of `parameter`, among the quests of the list's type: main story for the total list, side for the side list, `ENTANGLE` for the entangle list), `CHAPTER_COMPLETE` (every battle of the chapter, those that are not story-only, cleared at rank S), `EVENT_MISSION_CLEARED` (the stars of the event's quests), `SIDE_CHALLENGE_QUEST_CLEARED_COUNT` and `ENTANGLE_CHALLENGE_QUEST_CLEARED_COUNT` (cleared quests of that type in the chapter). Which quest type a list's chapter beans measure is **inferred** from the missions' names.
- **`DAILY_LOGIN_SPECIFIED_TIME`** has the hours in `parameter` (`0,23`): the mission counts 1 when the missions are read inside them (Japan time). The two daily login missions clear on the first read of the day.
- **Replaced lists** (your statement, 2026-12-06): the daily list is replaced every day at 00:00 Japan time and the weekly list every Monday at 00:00, the whole list at once, with all counts back at 0. Our rows carry a hidden `period` (the day, or the Monday) that is never sent; a read or action in a new period deletes the old rows and makes the new ones. Missions not received by then are lost.
- **Limited missions** follow their group's schedule (`limitedChallengeGroup.schedule`): rows are made only for missions whose event is running, between `startDate` and `closeDate`. A closed event is left out and its missions are not counted; if a row exists when its event closes, it stays and stops counting.

## Known limits

- The guild and arena beans (`GUILD_GREETING_*`, `GUILD_ITEM_REQUEST`, `ARENA_*`) stay at 0 because those screens do not exist (the guild screens are recorded in [Guild](55-guild.md)); `AUTH_LINK` (linking an outside account) too, and `MAIN_QUEST_MAX_DAMAGE` is not counted yet.
- The notification wording of the lists other than total was never seen, so they send none.
- Closed limited (event) missions are not offered at all: their quests may no longer be playable, and old rows are never made.
- A new daily or weekly list opens all missions at 0; whether the real server kept unreceived rewards of the day before is unknown (yours: the list is replaced entirely).
- The counts of ten-pulls and of skipped daily quests (`GACHA_COUNT`, the daily beans on `battle/skip`) are guesses.

## Notifications

When an action clears a total mission, its answer carries `floatingNotificationList` with the entries `トータルミッション達成` (the cleared one) and `トータルミッション解放` (the one it opened), each `{title, content: displayName, category: "PURPLE", slow: false, priority: false}` (verified once, `pilot/058`). The wording for the beginner and the other lists was never seen, so they send none.

## What our server does

- The lists built are all seven (`challenges.COUNTED`). Their rows are made when an action or a page reads them: a new account gets the missions without a predecessor (72 total, 17 beginner), and a count already reached clears at once. The real server's answer to the first counting action also held many unchanged rows (`level2/045`); ours sends the rows that changed or were made.
- `card/enforce/experience`, `bonds`, `limitBreak` and `revision` count their missions and answer with the changed rows. Other actions note what the player did with `act.count(bean, times)` (`battle/end`, `battle/skip`, `gacha/draw`, `gameUser/set/mypage`), and after every action that noted something or changed a quest `challenges.finish` counts it (`actions.AFTER`). Other actions that change a pilot (training, presents, costume changes) do not count yet; the next action or page read picks up the state beans.
- The receive actions pay through the gacha's reward code (`ITEM_<id>_<n>`, `CARD_`, `KMF_`), so pilots and KMFs become cards and KMF rows. The refusals ("nothing to receive") are made up.

Our implementation is `challenges.py`; the tests are `tests/test_challenges.py` and replay `pilot/058` and `pilot/062` against the real definitions.
