# Action responses and the battle flow

Date: 2026-11-08. Audience: you and Claude. Related: [API analysis](41-api-analysis.md), [Per-account models](43-account-models.md), [Native commands](44-native-commands.md).

**Method:** read-only. The minified web app in `work/webapp/app/web/js`, the C# data classes in `work/src`, and `work/offline/endpoints.tsv`. The C# field trees for the battle data are in `work/offline/schema_*.json` (private working files, ignored by git). **This analysis sent no request to any server.** The real server's rules (costs, rewards, validation, stat formulas) are server code and cannot be seen here.

## Result first

1. **Actions return changes as model rows, and the client merges them.** `setResponseStorage` takes a response object and, for every key that is a known model, **upserts rows by that model's unique key** (rows with the same key are replaced, new rows are added, nothing else is removed). An object model is replaced. So a stand-in can return **only the rows an action changed**.
2. **Deletions use a separate key.** A response may carry `deleted: {<modelId>: [keys...]}`. The cached code handles it for `userDeckList` (by `deckType`) after expedition actions. Other models were not checked.
3. **A generic stand-in rule works for most actions:** after an action, return the changed rows of the models that the calling page declares (`needModelIdObj`). The page then sees fresh state without the stand-in knowing the real rules. Costs and rewards are the stand-in's choice.
4. **Battles are decided by the client.** `battle/start` returns the whole battle description inside a `battle` key, Unity plays the fight, and the web app then posts the result to `battle/end`. The result carries `result`, `clearRank`, three mission flags and **the drop ids** (`dropIdList`), so the server does not simulate. It only has to compute rewards and state changes.
5. **The hard part of `battle/start` is the `battle` object.** It has about 683 fields in a deep tree (pilot and KMF stats, skills, enemy lists, quest data). The player side must be built from the account's cards and KMFs (rows already carry computed stats) and the enemy side from `npcList` and the quest row. The stat formulas are not visible.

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

157 of the 211 path constants have a caller in the web modules (all 180 modules, re-checked on 2026-11-09 after the missing ones were fetched; it was 141 on 2026-11-08). 54 have none: 32 debug paths and 22 others (13 `challenge` receive paths, probably built at runtime, 2 `arena`, 4 `system` loggers, `gameUser/review/reject`, `battle/navi/skip`, and the page route itself). Grouped (callable endpoints only):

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

## Battle data (verified in C#)

- The web page hands the battle to Unity with `PUSH_BATTLE` (or the arena and raid variants). `PushBattleBase` passes the JSON string to `BattleSceneController`, which parses it with Unity's `JsonUtility` as `QuestBattleStartData` (normal and raid battles) or `ArenaBattleStartData`.
- **`QuestBattleStartData`** (serialized fields): `affiliationData` (list of `affiliationId`, `affiliationGroupId`, `secretFlag`), `questData` (`questId`, `chapterNo`, `chapterTitle`, `questName`, `questType`, `questDifficulty`, `dailyType`, `areaName`, `recommendedStrength`, `enemyNum`, `fieldData`, `mapDataNo`, `initialSortieCost`, `placeUnitMaxCount`, win and lose conditions, BGM and more), `playerData` (`isCleared`, `clearRank`, `playerMissionData`, `pilotStatusData`, `knightmareStatusData`, `attackRangeData`, `priorityData`, pilot and KMF skill lists, `transformDetailData`, `affectorData`, `playerAttributeRankData`, ...) and `friendData` (`userPilotIds`). 683 leaf fields at depth five.
- **`ArenaBattleStartData`**: `arenaData`, `selfPlayerData`, `opponentPlayerData` (41 leaf fields at depth four, deeper levels not expanded).
- Unity answers the page twice through the callback: `BattleLoadedData` (`result`, `error`) when the scene has loaded, and the result when the fight ends.
- **`QuestBattleResultData`** (what comes back from the fight and goes into `battleResult`): `result`, `isAchieveMission1` to `3`, `dropIdList`, `clearRank`, `expeditionData`, `battleResultDetailData`, `defeatCount`, `usedPlayerSkill`, `multiFrontResultData`, `isRetryWeakened`. **`ArenaBattleResultData`**: `result`, `defeatSubTowerCount`, `defeatEnemyCount`, `defeatHugeEnemyCount`, `elapsedTimeMilliseconds`.
- `Utils.IsLoggingUser` makes the battle write detailed logs (`SendBattleLog`) and may send them to the server. Unverified where they go and under which condition.

## Gacha, shop and rewards in the master data (verified from `work/webapp/master`)

- **Reward codes** are strings: `CARD_<cardId>_<count>`, `KMF_<id>_<count>`, `ITEM_<NAME>_<count>` (for example `ITEM_GOLD_1000`, `ITEM_PRESENTED_MONEY_100`, `ITEM_EXP_10`, `ITEM_GACHA_MEDAL_<n>`, `ITEM_GACHA_RANK_<n>_TICKET_<n>`, `ITEM_CURE_AP_<n>_<n>`). `gachaExchangeList` (387 rows: 340 cards, 28 KMF, 10 tickets, 9 medals) and `loginBonusList` (7 rows) use them. A stand-in can parse them to grant rewards.
- **Gacha schedules** (`gachaScheduleList`, 12 rows, 9 selectable and 3 rare): cost per pull is visible in `gachaKindList` (`beanKind` `SELECTABLE` or `SELECTABLE10`, paid with `MONEY`, 300 and 3,000 in the first schedule). Displayed and bonus cards are listed. **The lottery tables are not**: `gachaLotteryId` and `gachaCardSetId` refer to server-side data, and `gacha/probability` returns the rates from the server. A stand-in must invent draw rates, for example uniform over `displayCardIdList` and the card pool of the rarity.
- **Exchange:** `needGachaPoint` per `gachaExchangeId`, so the point rule is visible.
- **Shop** (`shopList`, 12 shops): each `shopItemList` row has `consumeType` (`ITEM`: 308 rows, `PURCHASED_MONEY`: 115 rows), `needItemId`, `needNumber`, `num`. Costs are fully visible.
- **Levels:** `levelList` has the experience needed per account level (150 rows).

## What cannot be known offline

- Real costs and rewards of each action, drop tables, pity and probability rules, stat formulas for the battle object, and server-side validation. A stand-in invents these.
- The exact set of state keys that `battle/end`, `gacha/draw` and the other actions return. The generic rule above covers them for the page that calls.

## Next steps

1. Decide the stand-in's reward and cost policy (for example: actions always succeed, rewards come from the quest and shop master rows, nothing is ever spent).
2. Build the player side of the `battle` object from `userCardList` and `userKnightmareFrameList` rows and the enemy side from `npcList`, starting with the main-story quest path. Expand the C# trees deeper where the first battle fails.
3. Add a generated field tree for the remaining Unity data classes (`PushAdventure`, KMF commands) when those screens are wired.
