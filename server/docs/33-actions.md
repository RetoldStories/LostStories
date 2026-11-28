# Actions and state updates

1. **An action returns only the rows it changed**, and the app merges them into its stored models by each model's unique key (replace or add, never remove). An object model such as `user` is replaced.
2. **Deletions** use a separate key `deleted: {<model>: [keys]}` (seen for decks).
   **Real answers** (captured 2026-11-14: `money/init`, `chat/list`, `gacha/draw`, `battle/start`, `battle/end`) start with `resultCode` and `currentTime`, then the changed rows and objects, then fields of the action's own (`gachaAnimation`, `battle`, `userQuestResultId`, `battleResult`). For example `battle/end` returned `gameUser`, `userCardList`, `userStatusList`, `userItemList`, `userQuestList` and six challenge lists. The client posts JSON as `application/JSON`. Our server builds answers this way ([Our server](40-our-server.md#actions)).
3. **A generic rule covers most actions:** return the changed rows of the models the calling page uses. Costs and rewards are our server's choice.
4. **Battles are decided by the client.** `battle/start` returns a `battle` object, Unity plays it, the app posts the result (`result`, `clearRank`, mission flags, `dropIdList`) to `battle/end`. The server only computes rewards.
5. **The hard part is the `battle` object:** about 683 fields (pilot and KMF stats, skills, enemies, quest data). Field trees: `local/work/server/offline/schema_*.json` (private).

Read from the web app code and the C# data classes. The real server's rules (costs, rewards, drop rates, validation) cannot be seen.

## State merging (verified in `common/backboneCommon.js`, `common/storageSearchKey.js`)

Unique key per model (the field `setResponseStorage` matches rows by):

| Model | Unique key |
|---|---|
| `user` | `id` |
| `gameUser` | `userId` |
| `userArena` | `userArenaId` |
| `userStatusList` | `statusId` |
| `userCharaList` | `charaId` |
| `userCardList` | `userCardId` |
| `userCardLimitBreakList` | `cardId` |
| `userCardAttributeRankList` | `attribute` |
| `userCostumeList` | `costumeId` |
| `userEmblemList` | `emblemId` |
| `userKnightmareFrameList` | `userKnightmareFrameId` |
| `userKnightmareFrameCustomizeList` | `userKnightmareFrameCustomizeId` |
| `userKnightmareFrameKeyList` | `knightmareFrameId` |
| `userKnightmareFrameDevelopmentList` | `frameNo` |
| `userKnightmareFrameCollectionList` | `knightmareFrameId` |
| `userItemList` | `itemId` |
| `userChapterList` | `chapterId` |
| `userStoryList` | `storyId` |
| `userQuestList` | `questId` |
| `userDailyQuestList` | `dailyTypeName` |
| `userChallengeQuestDetailList` | `challengeQuestDetailId` |
| `userExpeditionAreaList` | `areaId` |
| `userEventExpeditionAreaList` | `eventId` |
| `userEventMultiFrontMapList` | `mapId` |
| `userEventMultiFrontGimmickList` | `gimmickId` |
| `userEventMultiFrontUsedGimmickList` | `gimmickId` |
| `userEventMultiFrontTotalRewardList` | `clearNum` |
| `userEventHighStrategicCommandList` | `areaId` |
| `userEventHighStrategicCommandRewardList` | `viewUniqueKey` |
| `userTrainingList` | `trainingRoomId` |
| `userGachaKindList` | `gachaKindId` |
| `userGachaPointList` | `gachaScheduleId` |
| `userGachaGroupPointList` | `gachaGroupId` |
| `userDeckList` | `deckType` |
| `userDailyChallengeList` | `challengeId` |
| `userWeeklyChallengeList` | `challengeId` |
| `userTotalChallengeList` | `challengeId` |
| `userBeginnerChallengeList` | `challengeId` |
| `userLimitedChallengeList` | `challengeId` |
| `userSideTotalChallengeList` | `challengeId` |
| `userEntangleTotalChallengeList` | `challengeId` |
| `userShopItemList` | `shopItemId` |
| `userSubscriptionList` | `moneyCode` |
| `userCommonMoneyBonusList` | `moneyCode` |
| `userBackgroundGroupList` | `backgroundGroupId` |

Notes:
- Models not in this table (all master data) are replaced as a whole.
- `userCardList`, `userKnightmareFrameList` and `userKnightmareFrameCustomizeList` trigger extra processing after a merge (card data helpers), so their rows should keep all fields of the schema.
- A merged `userStatusList` row with `statusId` `ACP` schedules the local "action points recovered" notification from the response's `currentTime`.
- `user.tutorialId` in a response switches the tutorial helper on or off.

## Endpoints (verified paths, payloads and callers from the cached code)

157 of the 211 endpoints have a caller in the web code. The ones without are 32 debug paths and 22 others (mostly `challenge` receive paths built at runtime, and loggers). The debug paths are out of scope ([Our server: design](40-our-server.md)). Callable endpoints by group:

| Group | Count | Endpoints |
|---|---|---|
| `guild` | 23 | `apply`, `applying/list`, `approve`, `assign`, `cancel`, `challengequest/status`, `change/leader`, `create`, `dissolve`, `edit`, `fire`, `itemrequest/doRequest`, `itemrequest/doResponse`, `itemrequest/receivePresent`, `join`, `leave`, `member/list`, `mission/receive`, `mission/receiveAll`, `reject`, `skill/setRights`, `skill/use`, `view` |
| `gameUser` | 14 | `initialize`, `read/announcement`, `review/accept`, `save/homeKnightmareFrameCustomize`, `set/bgm`, `set/birthDay`, `set/comment`, `set/display`, `set/emblem`, `set/favorite`, `set/mypage`, `set/name`, `set/sex`, `unset/bgm` |
| `knightmareFrame` | 13 | `addFavorite`, `carryIn`, `carryOut`, `color`, `development/receive`, `development/skip`, `development/start`, `dismantle`, `notUseColor`, `protect`, `removeFavorite`, `unProtect`, `useColor` |
| `card` | 10 | `addFavorite`, `archive/view`, `costume/dressUp`, `disassemble/limitBreak`, `enforce/bonds`, `enforce/experience`, `enforce/feature`, `enforce/limitBreak`, `enforce/revision`, `removeFavorite` |
| `arena` | 8 | `battle/end`, `battle/start`, `battleHistory`, `deck/get/oppUserArenaDeck`, `deck/save/defense`, `enter`, `matchHistory`, `save/matchResult` |
| `money` | 8 | `buy`, `cancel`, `dmm/payment`, `increase/dailyquest`, `init`, `order`, `shop/list`, `use` |
| `training` | 8 | `complete`, `completeAll`, `immediate`, `immediateAll`, `pilotBonusLvUp`, `rarityBonusLvUp`, `reset`, `start` |
| `user` | 8 | `create`, `dmm/relink`, `integrate`, `integrate/dryRun`, `set/birthday`, `set/password`, `terms/read`, `warning/read` |
| `battle` | 7 | `end`, `navi/start`, `skip`, `skipForEventResult`, `start`, `startEventHighStrategicCommand`, `startEventMultiFront` |
| `debug` | 6 | `backdoor/arena/battleCount/reset`, `backdoor/function/open/all`, `backdoor/gachaGroup/delete`, `backdoor/gameUser/initialize`, `backdoor/quest/open/all`, `backdoor/user/unlink` |
| `gacha` | 5 | `draw`, `exchange`, `probability`, `result`, `selectCard` |
| `auth` | 4 | `link`, `login`, `login/dryRun`, `unlink` |
| `expedition` | 4 | `area/return`, `area/skip`, `area/skipAll`, `area/start` |
| `multifront` | 4 | `gimmick/receive`, `map/goal`, `map/reset`, `map/reward` |
| `page` | 4 | `GachaHistory`, `PresentHistory`, `PresentList`, `ResumeBackground` |
| `chat` | 3 | `greeting`, `list`, `send` |
| `deck` | 3 | `save`, `saveList`, `set/name` |
| `knightmareFrameCustomize` | 3 | `enforce/revision`, `select`, `unlock` |
| `tutorial` | 3 | `battle/start`, `deck/save`, `start` |
| `account` | 2 | `check`, `delete` |
| `challenge` | 2 | `limited/receive/all`, `receive/all` |
| `chara` | 2 | `addBookmarkCostume`, `removeBookmarkCostume` |
| `present` | 2 | `receive`, `receive/all` |
| `search` | 2 | `guilds/_search`, `user_arenas/_search` |
| `item` | 1 | `use` |
| `knightmareFrameCollection` | 1 | `archive/view` |
| `knightmareFrameKey` | 1 | `disassemble` |
| `prologue` | 1 | `set/name` |
| `quest` | 1 | `story/end` |
| `shop` | 1 | `buy` |
| `sns` | 1 | `twitter/access` |
| `subscription` | 1 | `restore` |
| `system` | 1 | `logger` |

Payload fields and the response fields the cached code reads, per endpoint, are in `local/work/server/offline/endpoints.tsv`.

### First-run and core actions

| Endpoint | Payload fields | What the page needs back |
|---|---|---|
| `POST user/create` | empty body | `user` with `snsUserId` (saved by Unity) |
| `POST user/terms/read` | none | changed `user` and `gameUser` rows, so `needsAgreeTerms` stops |
| `POST user/warning/read` | none | acknowledgement |
| `POST user/dmm/relink` | none | `user` with `snsUserId` |
| `POST deck/save`, `POST deck/saveList`, `POST deck/set/name` | `deckType`, card ids, summed stats; `userDeckInfoList`; `deckType`, `name` | `userDeckList` rows (key `deckType`) |
| `POST battle/start` | `questId`, `deckType`, `areaId`, `mapId`, `challengeQuestDetailId`, `conditionIdList`, `oppUserArenaId`, `usedDailyQuestDropBoostItem`, `userCardIdList`, `userKnightmareFrameIdList` | state rows plus the `battle` object (see below). Arena: `arenaBattle`. Raid: `battle`. Errors: `resultCode: "error"` with `title` and `errorTxt` |
| `POST battle/end` | `battleResult`, `userQuestResultId`, `userArenaResultId`, `arenaResult`, `challengeQuestDetailId` | `battleResult` (with `rewardList`), `gameUser`, `userQuestList`, `userItemList`, `userCardList`, `userStatusList`, the challenge lists, `userChapterList` on a chapter's first clear ([below](#quests-and-battles-as-captured-2026-11-14-to-16)) |
| `POST battle/skip` | `questId`, `deckType`, `challengeQuestDetailId`, `usedDailyQuestDrop*` | `battleResult` plus the same state rows and `userDailyQuestList` ([below](#quests-and-battles-as-captured-2026-11-14-to-16)) |
| `POST gacha/draw` | `gachaScheduleId`, `gachaBeanKind`, `cardId` | drawn cards (`userCardList` rows), `userItemList`, `userGachaGroupList`, `userGachaPointList`. `GET gacha/result/<id>` replays a past pull of the history ([Gacha](43-gacha.md)) |
| `POST gacha/exchange`, `gacha/selectCard`, `gacha/probability` | `gachaExchangeId`, `num`; `cardIds`, `displayCardId`, `gachaScheduleId`; `gachaScheduleId` | state rows; probability table |

## Battle data

Our implementation and the full rules: [Battles](47-battles.md).


The web app hands the server's `battle` object to Unity with `PUSH_BATTLE`; Unity answers with `BattleLoadedData` and then the result (`QuestBattleResultData`: `result`, `isAchieveMission1` to `3`, `dropIdList`, `clearRank`, `defeatCount`, ...), which the app posts to `battle/end`. The start data is documented field by field in [Battle start format](35-battle-start-format.md).

## Quests and battles, as captured (2026-11-14 to 16)

From six battles in two captures (event quests `917001` twice, `917002`, `917003`; main story `424103`, `424104`), one skipped daily quest (`517002`), eleven story episodes (`421001` to `421011`) and one stamina item. Each point is verified in these answers unless marked otherwise; files in `local/work/captures/event1740/` and `event1740-battles/` (private).

- **`battle/start` charges nothing.** Its answer is the `battle` object, `userQuestResultId` (an id the client sends back with `battle/end`), the quest's `userQuestList` row (with the full quest object) and the deck's `userCardList` and `userKnightmareFrameList` rows.
- **Drops are decided at the start.** The server rolls the drops of the run and puts a `dropId` (a random string) on the enemies that carry one, in the wave events. The client reports the ids of the drops it collected in `battleResult.dropIdList`, and the answer's `rewardList` has exactly one reward per id (6 of 6 battles). About one enemy in three carried a drop (14 of 38, 14 of 51, 7 of 21, 11 of 30; 1 and 0 of 10 in `917001`). In the repeated `917001` the quest data (`questData`) was identical except for the drop: it is fixed per quest; `playerData` follows the account.
- **What can drop** is in the quest object: `uniqueQuestDropRewardList` (a `MISS` entry and the items, e.g. `GOLD` 10, `EXP` 1, `EXP_P` 1, `CARD_CRYSTAL_KING_BRONZE` 1) and `questDropLotteryInfoList` with an `efficiency` per item (meaning unknown, perhaps for display). The drop rates themselves are not sent: our server must choose them.
- **Stamina (`ACP`) is charged at `battle/end`:** the quest's `usedAtp` (event quests 7, main story 11, the daily quest 20 on skip), answered as the `userStatusList` row. It refills by `periodicPoint` (1) every `checkPeriod` (6) minutes, counted from `checkedAt` (verified: the in-game help, `js/user/HelpArrays.js`, "６分に１ずつ回復"; also the user's player knowledge). More from that help text (verified): spent stamina is returned on retire or game over; above the maximum (`MAX_ACP`) it does not refill over time; a player rank-up refills it fully.
- **Refilling stamina** (`ApCurePopupView.js`, verified unless marked): pizza with `item/use {itemId, num}`, `CURE_AP_50` ピザ（小） +50 (captured) and `CURE_AP_100` ピザ（大） +100 (`itemList`), not usable at full stamina; the popup allows as many as needed to reach the maximum, rounded up, so stamina can end above it. Sakuradite with `money/use {num: 1}`: costs 100, disabled below 100 Sakuradite, at full stamina, or after 30 uses a day (`gameUser.useMoneyDailyApCureCount`); it refills stamina fully, but by at least 100 (the user's player knowledge, 2026-11-16; the amount is the server's). Our server: `stamina.py` (2026-11-16).
- **First clear:** the quest row goes from `OPENED` / `NONE` to `CLEARED` with `bestQuestRank`, `clearedMission1` to `3` and the times `rewardSReceivedAt`, `rewardAReceivedAt`, `rewardBReceivedAt`, `rewardMissionCompleteReceivedAt`. It paid 200 free currency (`PRESENTED_MONEY`), exactly the quest's `rewardS` + `rewardA` + `rewardB` (60 + 40 + 100), and 2 `LIMIT_BREAK_RANK_3` (inferred: the reward for all three missions). Replays pay only the drops.
- **Player experience** rose by 3 per event battle (`gameUser.experience`); the pilots' experience did not change in any battle (their levels were capped, inferred).
- **`battle/skip`** (daily quest `517002`, `usedDailyQuestDropBoostItem: true`): no battle; costs one `SKIP_QUEST` item and the quest's 20 ACP, answers `battleResult` with a `rewardList` like `battle/end`. The drop boost item (`DAILY_QUEST_DROP_BOOST`, one used) doubled every drop: 11 drops of `CARD_CRYSTAL_ROOK_SILVER` gave 22.
- **`quest/story/end {questId}`** (a story episode, no battle): the episode's row becomes `CLEARED` (`bestQuestRank` `NONE`) and the next episode's row is answered too (`OPENED`); 50 free currency per episode on its first view (11 of 11). Details and the opening rule: [Quests](46-quests.md).
- **`item/use {itemId, num}`** (`CURE_AP_50`): ACP +50, answered as the `userStatusList` row and the item's `userItemList` row.
- **Quest pages:** `QuestTop` carries `anotherQuestDetailList` (61 entries) and 15 `userQuestList` rows besides its models; every quest page also has `eventList`, `campaignList` and `viewIconList`. `MainStoryTop` and `EventStoryTop` ask for `locationList`, `npcList` and `gimmickList` on their first call.

## Daily quest battles, as captured (2026-11-24)

From `battle.flows` (137 API calls, split into `local/work/captures/battle/`, private): 18 `battle/start` calls, 17 of them answered and each followed by `battle/end`, plus one `item/use` (`CURE_AP_50`). All 17 were daily quests (one tier or more of `KMF_FAR` (`519001`, `519002`), `KMF_NEAR` (`518001` to `518003`), `CARD_REVISION_ROOK_KING` (`516001`, `516003`, `517002`), `CARD_REVISION_KNIGHT_QUEEN` (`514001` to `514003`), `CARD_REVISION_BISHOP_STAR` (`512001` to `512003`) and `GOLD_CARD_EXP` (`510001` to `510003`)). Verified in these answers unless marked.

- **Same format as the event battles.** The `battle/start` answer has the same top level (`battle` with `questData`, `playerData` and one more key, `userQuestResultId`, `userQuestList`, the deck's rows); `battle/end` takes `userQuestResultId` and `battleResult` (`result`, `isAchieveMission1` to `3`, `dropIdList`, `clearRank`, `expeditionData`, `battleResultDetailData`, `defeatCount`, `usedPlayerSkill`, `multiFrontResultData`, `isRetryWeakened`). The request of `battle/start` is `questId`, `deckType` `MAIN1` and the two id lists; `usedDailyQuestDropBoostItem` is added only when the boost item is on.
- **One wave per quest**, `questType` `DAILY`, the win condition `INVADED` with parameter 5 (fewer than 5 enemies may get through) and the three missions `UNIT_RETIRE` 0, `UNIT_RETIRE` at most 3 and `PILOT_SKILL` at least 1, all read from `519001` only (the other quests are not compared yet).
- **Tiers set stamina and enemy count** (`usedAtp` in the quest object): 10 / 20 / 30 for tiers 1 / 2 / 3, enemies 15 to 20 / 30 to 38 / 50 to 54 (no `KMF_FAR` tier 3 was captured).
- **Drops are decided at the start**, as for event quests: the number of `dropId` entries in the start data equals the number of ids in `dropIdList` and of rewards in `rewardList`, in all 17 battles (4 to 14 per battle; the card revision quests carry the most, up to 14 drops for 38 enemies and 10 for 15).
- **The answer of `battle/end`** adds `userDailyQuestList` (one row: `dailyType` with `maxClearCount` 3, `maxAdditionalCount` 3, `dayOfWeekCoefficientMap`, `targetItemIds`, plus `dailyClearCount`, `dailyAdditionalCount`, `recentClearedAt`) next to the usual rows. Some answers also carry `userDailyChallengeList` and `floatingNotificationList` (the daily challenge was completed by the run, inferred).
- **An HTTP 500 at `battle/start`** (quest `511003`, a request with `usedDailyQuestDropBoostItem: true`, `deckType` `MAIN1` and both deck lists): the body was `{"resultCode": "error", "title": "予期せぬエラー", "errorTxt": "予期せぬエラーが発生しました。"}`. The cause is **unverified**: the quest may have been locked, the daily count used up (the most likely, see [Daily quests](47-battles.md)), or the boost item missing; the same quest started fine in a later recording. The game then reloaded `TopPage` and `MyPage`, so an `error` result may send the client back to the top page (inferred from the calls that followed, not tested). Our server can use this body for unexpected errors.

## Gacha, shop and rewards (from the master lists)

- **Reward codes** are strings such as `CARD_<id>_<count>`, `KMF_<id>_<count>`, `ITEM_GOLD_1000`. Our server can parse them to grant rewards.
- **Gacha:** costs are visible (`gachaKindList`), **draw rates are not** (server-side tables). Our server must invent them.
- **Shops:** every item's cost is visible (`shopList`). **Levels:** `levelList` has the experience per account level.

## Unknown offline

The real costs, rewards, drop tables and stat formulas, and exactly which models each action returns. Our server decides these itself.
