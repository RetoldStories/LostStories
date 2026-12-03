---
title: Add battles
type: Feature
state: closed
labels: [area:battles, component:offline-server]
milestone: Battles and gacha extras
old-id: I-6
closed: 2026-11-18
commits: [9bb5fab, 7b8dc66]
---

The actions `battle/start`, `battle/end` and `battle/skip`: the battle data
for a quest, drops, stamina charged per battle, first-clear and mission
rewards, and opening the quests that follow. Built from the quest
definitions and the captured battles.

Done for main story quests with a captured battle (`offline-server prepare
battles`); the deck's battle data is built from the account and the master
lists and checked against the captures. Quests without a captured battle
are refused (issue 034). Spec: `server/docs/47-battles.md`.
