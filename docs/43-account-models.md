# Per-account models (fake account schema)

Date: 2026-11-08. Audience: you and Claude. Related: [API analysis](41-api-analysis.md), [Menus and master data](22-menus-and-master-data.md), [Backup and private data](91-backup-and-privacy.md).

**Question:** what must the per-account part of a stand-in server's page responses contain? **Method:** read-only. For every page response in the cached web data I recorded **field names and JSON types only, never values or row counts**, and merged them per model. The result is private working data in `work/offline/model_schemas.json` (ignored by git). This page holds the same names and types, no account data. **No request was sent to any server.**

## Result first

1. **39 of the 45 per-account models are covered** with exact field lists. 6 were never loaded: `userEventHighStrategicCommandList`, `userEventHighStrategicCommandRewardList`, `userEventMultiFrontGimmickList`, `userEventMultiFrontTotalRewardList`, `userEventMultiFrontUsedGimmickList`, `userStoryList` (event and story-state models). `cardExpList` and the raid and multi-front master lists are also unseen (see the end).
2. **The schema comes from real responses, so it is the real server's shape.** Types are `int`, `str`, `bool`, `list`, `object`; a trailing `?` means the field was also `null` in some rows.
3. **14 models embed whole master rows.** A `userQuestList` row carries a full `quest` object, a challenge row carries its `challenge` object, a chapter row its `chapter`, and so on. A fake server has to join account rows to the master lists it already has (`work/webapp/master/`), not store copies.
4. **Formats (checked as masks, no values):**
   - Row ids such as `userCardId`, `userKnightmareFrameId`, `user.id`, `guildId` are **26-character opaque strings** (letters and digits, looks like a ULID, unverified). Master ids (`cardId`, `questId`) are integers.
   - `user.snsUserId` is a **UUID** string (36 characters).
   - Timestamps (`createdAt`, `clearedAt`, ...) are **ISO 8601 with microseconds and offset**, like `9999-99-99T99:99:99.999999+00:00` (digits masked). Seconds fractions sometimes have 5 digits instead of 6.
   - `deckType`, `statusId`, `itemId`, `bestQuestRank` and `closeFunctions` are short enum-like strings (underscore separated). Their allowed values were not collected.
5. **`userGachaGroupList` is not in `common/storageKey.js`**, but the server returns it anyway. The web code does not declare every field the server sends.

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

## Open points

- **Allowed values** of enum-like strings (`deckType`, `statusId`, `itemId`, `closeFunctions`, `expeditionAreaStatus`, `mapStatus`) are not recorded here. They can be read from the web code and the master lists without touching account data.
- **Empty collections** (`userCommonMoneyBonusList`, `userGachaGroupPointList`, `userGachaKindList`, `userSubscriptionList`) had no rows, so their field lists are unknown.
- **Unseen models** need their web code read (event screens are not cached), or can start empty.
- **A real account is large.** The fake account can be tiny or populated, see the next step.

## Next steps

1. **Done 2026-11-08:** pydantic models for the first-run path in `offline-server/src/offline_server/models.py`: `user`, `gameUser`, `userStatusList`, `userItemList`, `userDeckList`, `userCardList`, `userQuestList` (7 of 39). Generated once from the schema file, snake_case fields with camelCase aliases, embedded master rows as plain dicts, a field is optional if it was null or missing in some cached row. Checked by building a dummy row from the schema for each model, validating it and dumping it back by alias: all field names match (0 mismatches). Pydantic 2.14.3 installed with your OK.
2. **Decided with you:** a populated account, generated from the master lists (`work/webapp/master/`), not typed by hand. An empty mode can come later.
3. Next: the account generator (rows from the master lists), then the `/api/page/*` route returning models validated by these classes. The remaining 32 models answer `[]` for now.
4. Not yet decided: whether to generate the other 32 models the same way once the first seven work.
