---
title: Add the missions and their rewards
type: Feature
state: closed
labels: [component:offline-server]
milestone: Playable offline
closed: 2026-12-17
commits: [79da448, 431451d, 614a04e]
---

Let the player see their missions (daily, weekly, total, beginner and limited) and receive the rewards: `challenge/receive/all` and `challenge/limited/receive/all`, and the per-row receive paths the game builds at run time. The server answers none of them, and the answers of the actions that count toward a mission (a level-up, a revision) leave `userTotalChallengeList` out.

**Built 2026-12-06 for the pilot beans (server 0.11.0, not tried in the game yet):** the total and beginner lists are opened and counted, the receive actions of every list pay, `MissionTop` answers, and the pilot actions (experience, trust, limit break, revision) answer with the changed missions and their notifications. Spec: [Missions](../server/docs/51-missions.md). **Built 2026-12-06 (server 0.16.0, not tried in the game yet):** the quest, chapter, battle, gacha and menu-pilot beans; the daily and weekly lists, replaced every day and every Monday at 00:00 Japan time; the side, entangle and limited lists (closed events are left out). The enemies defeated are verified on the captures. **Still open:** the guild, arena and account-link beans, `MAIN_QUEST_MAX_DAMAGE`, and the notification wording of the lists other than total. The limits are listed in [Missions](../server/docs/51-missions.md#known-limits).

Two `challenge/receive/all` calls are in `data/sources/captures/level2/` (the answer has the changed `userTotalChallengeList`, `userItemList` and a `results` list of the presents). The captured answers carry the rows (`challengeId`, `clearedCount`, the master `challenge` object with its bean, such as `CARD_LEVEL_UP_COUNT`). Found 2026-12-06.

**Closed 2026-12-17:** built, not tried in the game. Leftovers (guild, arena and account-link beans, `MAIN_QUEST_MAX_DAMAGE`, notification wording) go to new issues in the Server repository.
