---
title: Allow rules as CSV
type: Feature
state: open
status: Backlog
labels: [component:offline-server]
old-id: I-30
---

Large uniform tables (drops, enemies, quests, maybe pilot and KMF changes,
login bonus, shop, levels) may be easier to edit as CSV in a spreadsheet
than as TOML. Must handle Excel's semicolons and decimal commas.

The rules are TOML for now (`offline-server/docs/40-our-server.md`). Candidates for CSV: drops, enemies (`npcList`), quests, and maybe the pilot and KMF changes, login bonus, gacha exchange, shop and levels. Your note, 2026-11-17. Related: issue 049.
