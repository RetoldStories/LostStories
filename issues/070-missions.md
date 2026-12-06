---
title: Add the missions and their rewards
type: Feature
state: open
status: Backlog
labels: [component:offline-server]
milestone: Playable offline
---

Let the player see their missions (daily, weekly, total, beginner and limited) and receive the rewards: `challenge/receive/all` and `challenge/limited/receive/all`, and the per-row receive paths the game builds at run time. The server answers none of them, and the answers of the actions that count toward a mission (a level-up, a revision) leave `userTotalChallengeList` out.

Two `challenge/receive/all` calls are in `local/work/captures/level2/` (the answer has the changed `userTotalChallengeList`, `userItemList` and a `results` list of the presents). The captured answers carry the rows (`challengeId`, `clearedCount`, the master `challenge` object with its bean, such as `CARD_LEVEL_UP_COUNT`). Found 2026-12-06.
