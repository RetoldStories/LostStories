# Missions

The mission screen (`MissionTop`) lists the player's goals with rewards in seven lists: daily, weekly, total (the permanent ones), beginner, limited (events), side and entangle (quest types). A mission counts one kind of event, its `bean`, and pays a reward once when it is cleared and received. This page records what the game sends and what the server answers, and what our implementation guesses.

Sources: the captures of 2026-12-06 (private): `local/work/captures/pilot/` (`061` the page `MissionTop` with 1,017 missions and a real account's progress, `057` and `058` two limit breaks, one of which cleared a mission, `062` `challenge/receive/all`), `local/work/captures/level2/` (24 revisions and 16 experience calls with the counts they changed), the web app code (`js/mission/MissionTop.js`, `js/system/apiPathMapping.js`) and the saved master lists `challengeGroupList` and `limitedChallengeGroupList`. **Verified** = seen in a capture, **inferred** = fits what was seen, **unknown** = guessed.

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
- `CLEAR_TOTAL_CHALLENGE_COUNT` is the number of total missions cleared.
- A count never goes down and never exceeds the mission's `count`.

Not counted yet: the beans of quests (`QUEST_CLEARED`, `CHAPTER_MISSION_CLEARED`, `CHAPTER_COMPLETE`, 226 + 143 + 60 total missions), KMFs, the guild, the arena, gacha pulls, daily and weekly counters and the limited missions. Their missions are opened and stay at 0.

## Notifications

When an action clears a total mission, its answer carries `floatingNotificationList` with the entries `トータルミッション達成` (the cleared one) and `トータルミッション解放` (the one it opened), each `{title, content: displayName, category: "PURPLE", slow: false, priority: false}` (verified once, `pilot/058`). The wording for the beginner and the other lists was never seen, so they send none.

## What our server does

- The lists built are the total and the beginner list (`challenges.COUNTED`). Their rows are made when a pilot action or a page reads them: a new account gets the missions without a predecessor (72 total, 17 beginner), and a count already reached clears at once. The real server's answer to the first counting action also held many unchanged rows (`level2/045`); ours sends the rows that changed or were made.
- `card/enforce/experience`, `bonds`, `limitBreak` and `revision` count their missions and answer with the changed rows. Other actions that change a pilot (training, gacha, presents, costume changes) do not count yet; the next action or page read picks up the state beans.
- The receive actions pay through the gacha's reward code (`ITEM_<id>_<n>`, `CARD_`, `KMF_`), so pilots and KMFs become cards and KMF rows. The refusals ("nothing to receive") are made up.
- Daily and weekly missions have no rows yet, so they do not reset; the resets are 00:00 JST (your statement).

Our implementation is `challenges.py`; the tests are `tests/test_challenges.py` and replay `pilot/058` and `pilot/062` against the real definitions.
