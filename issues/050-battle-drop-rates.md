---
title: Capture battle drop rates
type: Capture
state: open
status: Waiting for data
labels: [area:battles, state:human-work]
parent: 034
old-id: I-9
commits: [1999239]
---

Daily quests are measured now (2026-11-28, issue 062): 25 percent of the enemies drop, crystals and badges 65 to 35. The main story and event quests still use the guesses.

The real server never sends the drop rates of a quest, and we do not know what `efficiency` in `questDropLotteryInfoList` means. Many runs of one quest would show the real rates.

Work for people, not the agent (your decision, 2026-11-19, `docs/project/93-human-work.md`); the register entry I-9 is closed for that reason. Until then the server uses a guess: each enemy carries a drop with probability one in three, the item picked with equal weight (`rules/battle.toml`).
