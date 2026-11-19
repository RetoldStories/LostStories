---
title: Battle data for quests without a capture
type: Capture
state: open
status: Waiting for data
labels: [area:battles, component:offline-server]
milestone: Playable offline
old-id: I-34
---

`battle/start` needs the quest's waves and its enemies' battle values,
which only the real server's answer carries. Today 5 quests have them (2 of
the main story); the others are refused. Fill them in from more captures,
or generate waves from the quest object (enemy types, bases, enemy count).
See `offline-server/docs/47-battles.md`.

Your decision, 2026-11-18: the missing quests are filled in later. The server refuses `battle/start` for them meanwhile. Sub-issues: the reward guess (037), continuing a lost battle (043), drop rates (050) and enemy skills (051).
