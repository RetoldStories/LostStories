# Actions and state updates

Updated 2026-11-10. Audience: you and Claude. Related: [Replacing the server](30-replacing-the-server.md), [Account models](32-account-models.md), [Battle system](../../docs/game/13-battle-system.md).

Read from the web app code and the C# data classes. The real server's rules (costs, rewards, drop rates, validation) cannot be seen.

## In short

1. **An action returns only the rows it changed**, and the app merges them into its stored models by each model's unique key (replace or add, never remove). An object model such as `user` is replaced.
2. **Deletions** use a separate key `deleted: {<model>: [keys]}` (seen for decks).
   **Real answers** (captured 2026-11-14: `money/init`, `chat/list`, `gacha/draw`, `battle/start`, `battle/end`) start with `resultCode` and `currentTime`, then the changed rows and objects, then fields of the action's own (`gachaAnimation`, `battle`, `userQuestResultId`, `battleResult`). For example `battle/end` returned `gameUser`, `userCardList`, `userStatusList`, `userItemList`, `userQuestList` and six challenge lists. The client posts JSON as `application/JSON`. Our server builds answers this way ([Our server](40-our-server.md#actions)).
3. **A generic rule covers most actions:** return the changed rows of the models the calling page uses. Costs and rewards are our server's choice.
4. **Battles are decided by the client.** `battle/start` returns a `battle` object, Unity plays it, the app posts the result (`result`, `clearRank`, mission flags, `dropIdList`) to `battle/end`. The server only computes rewards.
5. **The hard part is the `battle` object:** about 683 fields (pilot and KMF stats, skills, enemies, quest data). Field trees: `work/offline/schema_*.json` (private).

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

Payload fields and the response fields the cached code reads, per endpoint, are in `work/offline/endpoints.tsv`.

### First-run and core actions

| Endpoint | Payload fields | What the page needs back |
|---|---|---|
| `POST user/create` | empty body | `user` with `snsUserId` (saved by Unity) |
| `POST user/terms/read` | none | changed `user` and `gameUser` rows, so `needsAgreeTerms` stops |
| `POST user/warning/read` | none | acknowledgement |
| `POST user/dmm/relink` | none | `user` with `snsUserId` |
| `POST deck/save`, `POST deck/saveList`, `POST deck/set/name` | `deckType`, card ids, summed stats; `userDeckInfoList`; `deckType`, `name` | `userDeckList` rows (key `deckType`) |
| `POST battle/start` | `questId`, `deckType`, `areaId`, `mapId`, `challengeQuestDetailId`, `conditionIdList`, `oppUserArenaId`, `usedDailyQuestDropBoostItem`, `userCardIdList`, `userKnightmareFrameIdList` | state rows plus the `battle` object (see below). Arena: `arenaBattle`. Raid: `battle`. Errors: `resultCode: "error"` with `title` and `errorTxt` |
| `POST battle/end` | `battleResult`, `userQuestResultId`, `userArenaResultId`, `arenaResult`, `challengeQuestDetailId` | `userQuestList`, `userItemList`, `userCardList`, `userStatusList`, `userChapterList` rows, rewards. Exact keys unknown |
| `POST battle/skip` | `questId`, `deckType`, `challengeQuestDetailId`, `usedDailyQuestDrop*` | `battleResult` plus the same state rows |
| `POST gacha/draw` | `gachaScheduleId`, `gachaBeanKind`, `cardId` | drawn cards (`userCardList` rows), `userItemList`, `userGachaGroupList`, `userGachaPointList`. `GET gacha/result` shows the result page |
| `POST gacha/exchange`, `gacha/selectCard`, `gacha/probability` | `gachaExchangeId`, `num`; `cardIds`, `displayCardId`, `gachaScheduleId`; `gachaScheduleId` | state rows; probability table |

## Battle data

The web app hands the server's `battle` object to Unity with `PUSH_BATTLE`; Unity answers with `BattleLoadedData` and then the result (`QuestBattleResultData`: `result`, `isAchieveMission1` to `3`, `dropIdList`, `clearRank`, `defeatCount`, ...), which the app posts to `battle/end`. The start data is documented field by field in [Battle start format](35-battle-start-format.md).

## Gacha, shop and rewards (from the master lists)

- **Reward codes** are strings such as `CARD_<id>_<count>`, `KMF_<id>_<count>`, `ITEM_GOLD_1000`. Our server can parse them to grant rewards.
- **Gacha:** costs are visible (`gachaKindList`), **draw rates are not** (server-side tables). Our server must invent them.
- **Shops:** every item's cost is visible (`shopList`). **Levels:** `levelList` has the experience per account level.

## Unknown offline

The real costs, rewards, drop tables and stat formulas, and exactly which models each action returns. Our server decides these itself.
