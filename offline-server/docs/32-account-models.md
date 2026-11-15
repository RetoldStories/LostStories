# Per-account models

Updated 2026-11-10. Audience: you and Claude. Related: [Replacing the server](30-replacing-the-server.md), [Actions and state updates](33-actions.md), [Our server: design](40-our-server.md).

What the per-account part of a page response contains. Field names and types were taken from the cached responses, **never values**. Working file: `work/offline/model_schemas.json` (private).

## In short

- **39 of the 45 per-account models have exact field lists.** Missing: six event and story-state models (`userEventHighStrategicCommandList`, `userEventHighStrategicCommandRewardList`, `userEventMultiFrontGimmickList`, `userEventMultiFrontTotalRewardList`, `userEventMultiFrontUsedGimmickList`, `userStoryList`). Four lists were always empty, so their fields are unknown.
- **Some rows embed whole master rows** (a quest row carries its `quest` object). Our server joins them from the master lists instead of storing copies.
- **Formats:** row ids such as `userCardId` are 26-character strings (ULID-like). `user.snsUserId` is a UUID. Master ids are integers. Timestamps are ISO 8601 with microseconds and offset, like `2026-11-08T12:00:00.000000+00:00`.
- **The tutorial is controlled by `user.tutorialId`.** Null or missing means finished ([Tutorial flow](41-tutorial-flow.md)).
- Pydantic models exist for 7 of them in `offline-server/src/offline_server/models.py` (`user`, `gameUser`, `userStatusList`, `userItemList`, `userDeckList`, `userCardList`, `userQuestList`).

Types: `int`, `str`, `bool`, `list`, `object`. Nested objects are master rows.

## Models and fields

Top-level fields only. Nested objects are listed as `object` or `list of object`; their contents are master rows (see 3).

| Model | Shape | Fields | Field list (name and type) |
|---|---|---|---|
| `gameUser` | object | 66 | `announcementViewAt` str, `backgroundGroupId` int, `birthDay` int, `birthMonth` int, `clearedNativeCacheAt` str, `closeFunctions` str, `comment` str, `continuousLoginDayCount` int, `createdAt` str, `emblemId` int, `experience` int, `favoriteUserCardId` str, `forceTopTransition` bool, `freeGachaAt` str, `guildGreetingAt` str, `guildId` str, `guildMemberId` str, `homeBgmItemId` str, `homeKnightmareFrameCustomizeId1` int, `homeKnightmareFrameCustomizeId2` int, `homeKnightmareFrameCustomizeId3` int, `homeKnightmareFrameCustomizeId4` int, `homeKnightmareFrameCustomizeId5` int, `homeKnightmareFrameCustomizeId6` int, `homeUserKnightmareFrameCustomizeId1` str, `homeUserKnightmareFrameCustomizeId2` str, `homeUserKnightmareFrameCustomizeId3` str, `homeUserKnightmareFrameCustomizeId4` str, `homeUserKnightmareFrameCustomizeId5` str, `homeUserKnightmareFrameCustomizeId6` str, `lastAccessDate` str, `lastLoginDate` str, `loginBonusBirthdayGetAt` str, `loginBonusComebackGetAt` str, `loginBonusComebackGetDay` int, `loginBonusComebackLimitAt` str, `loginBonusComebackPattern` str, `loginBonusCount` int, `loginBonusGetAt` str, `loginBonusPattern` str, `loginBonusPatternSetAt` str, `loginBonusStartDashGetAt` str, `loginBonusStartDashGetDay` int, `loginBonusStartDashPattern` str, `loginBonusTotalGetAt` str, `loginBonusTotalGetDay` int, `loginDayCount` int, `maxSortieCount` int, `myPageCard` object, `myPageCardId` int, `name` str, `passwordNotice` bool, `playerId` str, `rank` int, `receivedGuildGreetingRewardAt` str, `secondLastLoginDate` str, `sex` str, `sortieCount` int, `sortieStartedAt` str, `subscriptionFreeTrialCount` int, `totalExpForCurrentLevel` int, `totalExpForNextLevel` int, `useMoneyDailyApCureCount` int, `usedPlayerSkillAt` str, `userId` str, `userReviewStatus` str |
| `user` | object | 19 | `birthDay` str, `chapterId` int, `createdAt` str, `externalPlatform` str, `id` str, `identityProvider` str, `model` str, `monthlyPurchase` int, `os` str, `partId` int, `platform` str, `purchaseAt` str, `relink` bool, `snsUserId` str, `startDashCampaignExpiredAt` str, `startDashGachaExpiredAt` str, `startDashLoginBonusExpiredAt` str, `totalPurchase` int, `transferId` str |
| `userArena` | object | 24 | `arenaRank` str, `battleCount` int, `createdAt` str, `defensePosition` str, `defensePositionEnterAt` str, `entryDate` str, `gimmickPosition` str, `lastPoint` int, `maxBattleCount` int, `point` int, `searchCount` int, `sex` str, `strength` int, `userArenaId` str, `userKnightmareFrameCustomizeId1` str, `userKnightmareFrameCustomizeId10` str, `userKnightmareFrameCustomizeId2` str, `userKnightmareFrameCustomizeId3` str, `userKnightmareFrameCustomizeId4` str, `userKnightmareFrameCustomizeId5` str, `userKnightmareFrameCustomizeId6` str, `userKnightmareFrameCustomizeId7` str, `userKnightmareFrameCustomizeId8` str, `userKnightmareFrameCustomizeId9` str |
| `userBackgroundGroupList` | list of objects | 2 | `backgroundGroupId` int, `createdAt` str |
| `userBeginnerChallengeList` | list of objects | 5 | `challenge` object, `challengeId` int, `clearedAt` str, `clearedCount` int, `receivedAt` str |
| `userCardAttributeRankList` | list of objects | 5 | `attribute` str, `createdAt` str, `exp` int, `level` int, `nextCardAttributeRank` object |
| `userCardLimitBreakList` | list of objects | 3 | `cardId` int, `createdAt` str, `quantity` int |
| `userCardList` | list of objects | 37 | `avoidRate` int, `blockNum` int, `bondsLevel` int, `bondsPoint` int, `bonusList` list of object, `cardId` int, `cardSkillLevel1` int, `cardSkillLevel2` int, `cardSkillLocked1` bool, `cardSkillLocked2` bool, `cost` int, `costumeId` int, `createdAt` str, `defenseAdjust` int, `expeditionDeadFlg` bool, `expeditionHp` int, `expeditionHpOfDefault` int, `expeditionHpOfPassiveRise` int, `experience` int, `farAttackAdjust` int, `farAttackInterval` int, `farHitAccuracy` int, `favorite` bool, `hp` int, `isArchiveNew` bool, `isNew` bool, `lbCount` int, `level` int, `nearAttackAdjust` int, `nearAttackInterval` int, `nearHitAccuracy` int, `relocationTime` int, `revision` int, `revisionClass` int, `strength` int, `unlockedFeatureIdList` list, `userCardId` str |
| `userChallengeQuestDetailList` | list of objects | 3 | `challengeQuestDetailId` int, `createdAt` str, `opened` bool |
| `userChapterList` | list of objects | 5 | `chapter` object, `chapterId` int, `clearedAt` str, `createdAt` str, `maxDamage` int |
| `userCharaList` | list of objects | 3 | `bookmarkCostume` bool, `charaId` int, `createdAt` str |
| `userCommonMoneyBonusList` | list of objects | 0 |  |
| `userCostumeList` | list of objects | 2 | `costumeId` int, `createdAt` str |
| `userDailyChallengeList` | list of objects | 5 | `challenge` object, `challengeId` int, `clearedAt` str, `clearedCount` int, `receivedAt` str |
| `userDailyQuestList` | list of objects | 6 | `createdAt` str, `dailyAdditionalCount` int, `dailyClearCount` int, `dailyType` object, `dailyTypeName` str, `recentClearedAt` str |
| `userDeckList` | list of objects | 22 | `createdAt` str, `deckType` str, `userCardId1` str, `userCardId10` str, `userCardId2` str, `userCardId3` str, `userCardId4` str, `userCardId5` str, `userCardId6` str, `userCardId7` str, `userCardId8` str, `userCardId9` str, `userKnightmareFrameId1` str, `userKnightmareFrameId10` str, `userKnightmareFrameId2` str, `userKnightmareFrameId3` str, `userKnightmareFrameId4` str, `userKnightmareFrameId5` str, `userKnightmareFrameId6` str, `userKnightmareFrameId7` str, `userKnightmareFrameId8` str, `userKnightmareFrameId9` str |
| `userEmblemList` | list of objects | 3 | `createdAt` str, `emblemId` int, `userId` str |
| `userEntangleTotalChallengeList` | list of objects | 5 | `challenge` object, `challengeId` int, `clearedAt` str, `clearedCount` int, `receivedAt` str |
| `userEventExpeditionAreaList` | list of objects | 11 | `additionalSortieCount` int, `createdAt` str, `eventId` int, `latestMaxTotalSortieCountUpdatedAt` str, `maxSortieCount` int, `maxTotalSortieCount` int, `sortieCount` int, `sortieCountBySubscriptionBonus` int, `sortieStartedAt` str, `stock` bool, `totalSortieCount` int |
| `userEventMultiFrontMapList` | list of objects | 4 | `createdAt` str, `eventId` int, `mapId` int, `mapStatus` str |
| `userExpeditionAreaList` | list of objects | 7 | `area` object, `areaId` int, `clearedAt` str, `createdAt` str, `expeditionAreaStatus` str, `isNew` bool, `startedAt` str |
| `userGachaGroupPointList` | list of objects | 0 |  |
| `userGachaKindList` | list of objects | 0 |  |
| `userGachaPointList` | list of objects | 3 | `createdAt` str, `gachaScheduleId` int, `point` int |
| `userItemList` | list of objects | 5 | `createdAt` str, `environmentId` str, `itemId` str, `quantity` int, `total` int |
| `userKnightmareFrameCollectionList` | list of objects | 3 | `createdAt` str, `isArchiveNew` bool, `knightmareFrameId` int |
| `userKnightmareFrameCustomizeList` | list of objects | 17 | `attack` int, `attackType` str, `attackTypeDescription` str, `blockNum` int, `bonusList` list, `cost` int, `createdAt` str, `defense` int, `knightmareFrameCustomizeId` int, `knightmareFrameSkillLevel` int, `locked` bool, `revision` int, `revisionClass` int, `selected` bool, `strength` int, `userKnightmareFrameCustomizeId` str, `userKnightmareFrameId` str |
| `userKnightmareFrameDevelopmentList` | list of objects | 6 | `createdAt` str, `endAt` str, `frameNo` int, `knightmareFrameId` int, `receivedAt` str, `startAt` str |
| `userKnightmareFrameKeyList` | list of objects | 3 | `createdAt` str, `knightmareFrameId` int, `quantity` int |
| `userKnightmareFrameList` | list of objects | 11 | `createdAt` str, `expeditionDeadFlg` bool, `favorite` bool, `first` bool, `isInStorage` bool, `isNew` bool, `knightmareFrameId` int, `protection` bool, `skillPoint` int, `useCustomColor` bool, `userKnightmareFrameId` str |
| `userLimitedChallengeList` | list of objects | 5 | `challenge` object, `challengeId` int, `clearedAt` str, `clearedCount` int, `receivedAt` str |
| `userQuestList` | list of objects | 14 | `bestQuestRank` str, `clearedAt` str, `clearedMission1` bool, `clearedMission2` bool, `clearedMission3` bool, `createdAt` str, `isNew` bool, `quest` object, `questId` int, `questStatus` str, `rewardAReceivedAt` str, `rewardBReceivedAt` str, `rewardMissionCompleteReceivedAt` str, `rewardSReceivedAt` str |
| `userShopItemList` | list of objects | 5 | `createdAt` str, `num` int, `opened` bool, `recentExchangedAt` str, `shopItemId` int |
| `userSideTotalChallengeList` | list of objects | 3 | `challenge` object, `challengeId` int, `clearedCount` int |
| `userStatusList` | list of objects | 6 | `checkPeriod` int, `checkedAt` str, `createdAt` str, `periodicPoint` int, `point` int, `statusId` str |
| `userSubscriptionList` | list of objects | 0 |  |
| `userTotalChallengeList` | list of objects | 5 | `challenge` object, `challengeId` int, `clearedAt` str, `clearedCount` int, `receivedAt` str |
| `userTrainingList` | list of objects | 26 | `completionStatus` str, `createdAt` str, `opened` bool, `payedRewardCodeList` list, `pilotTypeBonusBishop` int, `pilotTypeBonusKing` int, `pilotTypeBonusKnight` int, `pilotTypeBonusQueen` int, `pilotTypeBonusRook` int, `pilotTypeBonusStar` int, `rarityBonus1Lv` int, `rarityBonus2Lv` int, `rarityBonus3Lv` int, `rarityBonus4Lv` int, `receivedAt` str, `scheduledCompletionTime` str, `startedAt` str, `status` str, `timeType` str, `trainingRoom` object, `trainingRoomId` int, `userCardId1` str, `userCardId2` str, `userCardId3` str, `userCardId4` str, `userCardId5` str |
| `userWeeklyChallengeList` | list of objects | 5 | `challenge` object, `challengeId` int, `clearedAt` str, `clearedCount` int, `receivedAt` str |

## Embedded master rows

| Model | Embedded field | Joins to |
|---|---|---|
| `userQuestList` | `quest` | quest master lists (main, another, challenge, side, entangle) |
| `userChapterList` | `chapter` | chapter master |
| `userExpeditionAreaList` | `area` | expedition area master |
| `userTrainingList` | `trainingRoom` | training room master |
| `userDailyQuestList` | `dailyType` | daily quest type |
| `userCardAttributeRankList` | `nextCardAttributeRank` | attribute rank table |
| `gameUser` | `myPageCard` | card master and card state |
| `user*ChallengeList` (7 models) | `challenge` | challenge master (`challengeQuestList` family) |

## Enum values (collected 2026-11-08)

Distinct categorical values seen in the cached responses (no ids, no personal data), plus values the web code compares against.

| Field | Values |
|---|---|
| `userDeckList.deckType` | `MAIN1` to `MAIN15`, `ARENA`, `EXPEDITION`, `EXPEDITION2` to `EXPEDITION5`, `MULTI_FRONT` |
| `userStatusList.statusId` | `ACP`, `BTP`, `UEP` and `MAX_ACP`, `MAX_BTP`, `MAX_UEP`, `MAX_DECK`, `MAX_FRIEND` (current and maximum pairs, meanings unverified) |
| `userExpeditionAreaList.expeditionAreaStatus` | `CANDIDATE`, `OPENED`, `SORTIE`, `RETURN`, `CLEAR` |
| `userEventMultiFrontMapList.mapStatus` | `NOT_OPENED`, `OPENED`, `INVALID` |
| `userQuestList.bestQuestRank` | `S`, `A`, `B`, `NONE` |
| `userTrainingList.status` | `NOT_OPENED`, `TRAINING`, `COMPLETION` |
| `userTrainingList.completionStatus` | `GOOD`, `GREAT`, `EXCELLENT`, or null |
| `userTrainingList.timeType` | `NINE_HOUR`, `TWELVE_HOUR`, or null |
| `userDailyQuestList.dailyTypeName` | `GOLD_CARD_EXP`, `KMF_NEAR`, `KMF_FAR`, `CARD_REVISION_KNIGHT_QUEEN`, `CARD_REVISION_ROOK_KING`, `CARD_REVISION_BISHOP_STAR` |
| `userItemList.environmentId` | `COMMON`, `PC` |
| `user.platform` | `DMM` |
| `userArena.arenaRank` | single letters, `C` seen |
| `gameUser.closeFunctions` | a string of locked function names. Values in the web code: `ENTANGLE_QUEST`, `EXPEDITION`, `GUILD`, `ARENA`; the cache showed `KMF_COLOR` |
| `userCardList.revisionClass` | 1, 2, 3, 4, 6 |
| `userKnightmareFrameCustomizeList.attackType` | strings `"0"` to `"4"` and `"6"` |

Not known: the meaning of the `statusId` values and the separator in `closeFunctions` (only one name seen).
