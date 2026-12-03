---
title: Add daily quests
type: Feature
state: closed
labels: [area:battles, area:quests, component:offline-server]
milestone: Daily content and shop
closed: 2026-11-28
---

The daily quests (30 quests in six types) are playable: each type has a clear
limit per day that resets at 0:00 Japan time, one more clear can be bought for
25 Sakuradite, and on a type's bonus weekday every drop pays double.

Built from the battles you recorded on 2026-11-24 to 28: 26 of the 30 quests
had their battle data then (the last four came on 2026-11-29, see issue 034),
and the drop chance and item shares of daily quests are
measured from those 31 runs (25 percent of the enemies drop; crystals and
badges 65 to 35). Not tried in the game yet. Spec: the daily section of
`server/docs/47-battles.md`; code: `server/prototype/src/offline_server/daily.py`.
