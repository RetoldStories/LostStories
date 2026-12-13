# Guild

The guild (騎士団, "order of knights") is a group of players with a chat, a daily item-request exchange, shared missions that fill a pool of mission points, and skills bought with those points. This page records what the game's guild screens send and expect, from one recording of 2026-12-06 (evening, 2026-12-07 05:57 in Japan; `data/sources/captures/guild.flows`, split into `data/sources/captures/guild/`; private, it holds a real guild's members and chat, so nothing of their content is copied here). **Our server answers none of this yet**: there is no guild, and the guild mission beans stay at 0 ([Missions](51-missions.md)). Everything below is from that one recording unless marked otherwise; nothing is verified in the game.

## What was recorded

18 calls from a player who is a member of a guild with 15 members, visiting the screens one after the other. Not recorded: guild management (create, join, leave, settings, approving applications), the greeting action, receiving a mission reward, buying a skill, and answering another member's item request.

| Call | Screen | Count |
|---|---|---|
| `page/GuildTop` | guild home | 3 (one with `gameUser`) |
| `chat/list`, `chat/send` | chat on the home screen | 7 lists, 1 send |
| `page/GuildItemRequestTop` | item requests | 2 |
| `guild/itemrequest/doRequest` | ask for an item | 1 |
| `page/GuildSkillTop` | guild skills | 1 |
| `page/GuildMissionTop` | guild missions | 1 |
| `page/DailyQuestTop` | the daily quest screen, called once between the guild pages | 1 |

## The guild home (`page/GuildTop`)

- **`guild`:** `guildId`, `name`, `comment`, `roomId` (the chat room), `joinConditions`, `activityPolicy`, `activityTime`, `missionPoint` (the pool), `createdAt`.
- **`guildMemberList`:** one row per member: `guildMemberId`, `position` (`LEADER`, `SUBLEADER`, `MEMBER` seen), the shown pilot as `myPageCard` (`cardId`, `level`, `lbCount`, `revisionClass`, `cardSkillLocked1`, `cardSkillLocked2`, `guildId`, `createdAt`), `rank`, `maxStrength`, `name`, `comment`, `emblemId`, `weeklyTotalCount`, `eventTotalCount`, `eventRaidTotalScore`, `arenaRank`, `lastLoginDate`, `ownFlag` (this is the player) and `skillRights`.
- **Counters next to the lists:** `clearedMissionCount`, `itemRequestCount`, `enableSkillCount`, `receivedGoldNum`, `greetingMemberNum`, `unapprovedList` (applications waiting; empty here), plus the usual `eventList`, `campaignList` and `viewIconList` of every page.
- The first answer also carries `gameUser`; the later ones leave it out.

## Chat (`chat/list`, `chat/send`)

- **`chat/list`** answers `chatList`, the last 20 messages: `roomId`, `instanceId`, `guildMemberId`, `name`, `favoriteCardId`, `favoriteCardRevisionClass`, `message`, `createdAt`, `ttl`. The game asks again each time it opens the home screen (7 times in 18 calls).
- **`chat/send`** takes `{"message": "[stamp=0002]"}` and answers only `resultCode`. A stamp is a message of the form `[stamp=NNNN]` (inferred from this one call).
- Unverified: whether the list is polled on a timer, and whether `ttl` is the time the message stays.

## Item requests

A member asks the guild for an item; the others give some of it, each within daily and per-gift limits.

- **`page/GuildItemRequestTop`:** `dailyPresentedNum` (0 here), `dailyLimitPresentNum` (10), `oneTimeLimitPresentNum` (2), `itemRequestList` (requests of the guild) and `itemResponseList` (requests the player may answer). Both lists were empty before the request.
- **`guild/itemrequest/doRequest`**, body `{"guildRequestItemId": 1}`. The answer carries the new request in `itemRequestList` (`requestId`, `itemId`, `itemName`, `position`, `enableReceiveNum` 10, `receivedNum` 0, `startAt`, `endAt` 8 hours later, `coolTimeAt` equal to `endAt`, `ownFlag`, `receivedGotFlag`, `sendPresentNum`, `myPageCard`, `createdAt`), the two limits, and **`userTotalChallengeList`** with the one mission this advanced: challenge 1100580, bean `GUILD_ITEM_REQUEST`, count 10, cleared 2 times. The requested item (`CARD_CRYSTAL_KNIGHT_BRONZE`, 突撃の秘石・銅) comes from a list of requestable items; its id 1 is the request item id, and the master list of them is not looked at yet.
- Not recorded: answering a request, receiving the gifts (`receivedGotFlag`), the `GUILD_REQUEST` bean (a request that succeeds), the cool-down.

## Guild skills (`page/GuildSkillTop`)

Seven skills, each bought with mission points (`usePoint`); the page also carries `missionPoint` and `guildMemberList`. Code, price, effect (the game's own texts, short):

| Code | Points | Effect |
|---|---|---|
| `GREETING_ENHANCEMENT_A` | 50 | A greeted player gets 100 more Geass coins |
| `GREETING_ENHANCEMENT_B` | 100 | Greeting gives 50 more stamina |
| `ITEM_REQUEST_ENHANCEMENT` | 100 | One item request may ask for 10 more items |
| `ITEM_REQUEST_ENHANCEMENT_A` | 50 | One gift may hold 2 more items |
| `ITEM_REQUEST_ENHANCEMENT_B` | 50 | The daily gift limit rises by 10 |
| `ITEM_REQUEST_ENHANCEMENT_G` | 100 | One gift pays 100 more Geass coins |
| `ITEM_REQUEST_REUSE` | 100 | The item request's cool-down is 0 |

Unverified: how a skill is bought (no call recorded) and how long it lasts; `enableSkillCount` on the home screen counts the active ones.

## Guild missions (`page/GuildMissionTop`)

- **`guildChallengeList`:** six rows, one per mission of the guild's group (`guildChallengeGroup` kind `GUILD`, id 1). A row has `guildId`, `guildChallengeId`, `challengeAt` (the next reset, 00:00 JST of the following day), `count` (the guild's progress), `cleared`, `received`, `challengeFlag`, `ownCleared`, `ownCount` (this player's share) and the full definition in `guildChallenge`: `id`, `groupId`, `bean`, `count` (the goal), `displayName`, `rewardComment`, `skillPoint`, `sortKey`, `guildChallengeGroup`.
- **The six missions** (ids `1000000` to `1000005`; `skillPoint` is what a cleared mission adds to the pool):

| Id | Bean | Goal | Points | Parameter |
|---|---|---|---|---|
| 1000000 | `GUILD_LOGIN` | 5 members log in | 100 | |
| 1000001 | `GUILD_REQUEST` | 15 item requests succeed | 50 | |
| 1000002 | `GUILD_QUEST_CHALLENGE_2` | 5 members clear a challenge quest | 50 | the tower floors `740001` to `744601` (23 ids) |
| 1000003 | `GUILD_DAILY_QUEST_DAILY_COUNT` | 30 daily-quest clears | 40 | |
| 1000004 | `GUILD_DAILY_QUEST_DAILY_COUNT` | 50 daily-quest clears | 30 | |
| 1000005 | `GUILD_DAILY_QUEST_DAILY_COUNT` | 100 daily-quest clears | 20 | |

- **`missionPoint`** (the pool, 15,990 here) is on this page, the skills page and the home screen's `guild`. Cleared missions add their points, skills spend them (unverified; no reward or purchase was recorded).
- **Reset:** `challengeAt` is the next midnight Japan time, so the list is probably replaced every day like the daily missions ([Missions](51-missions.md)); unverified.
- **Counted per guild:** a member's clear raises the guild's `count`; the player's own share is `ownCount`. For a single offline player the guild is one account, so `count` and `ownCount` would be equal; a real guild's other members are not simulated yet.
- The player's own mission `GUILD_ITEM_REQUEST` (above) is a different thing: a normal row of the total list, counted on the player.

## For our server (not built)

- **Needs a decision:** a guild of one (the player is the leader, `15` members are not needed) or a fixed fake guild with made-up members. The player-side calls (home, chat, requests, skills, missions) can answer from the account alone.
- **Data to prepare:** the six mission definitions and the seven skills are in the recording; a `bootstrap` step would collect them like the other mission lists, from `GuildMissionTop` and `GuildSkillTop`. The list of requestable items (`guildRequestItemId`) is not in the recording.
- **Beans to count:** `GUILD_LOGIN`, `GUILD_REQUEST`, `GUILD_QUEST_CHALLENGE_2`, `GUILD_DAILY_QUEST_DAILY_COUNT`, and the player's `GUILD_ITEM_REQUEST` and `GUILD_GREETING_*`.
- **Open:** joining and leaving, management, the greeting action, receiving the mission reward, buying a skill, answering a request. Nothing about them was recorded; the unbuilt guild actions answer nothing today.
