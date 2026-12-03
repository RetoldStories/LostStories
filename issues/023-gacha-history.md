---
title: Add the gacha history
type: Feature
state: closed
labels: [area:gacha, component:offline-server]
milestone: Battles and gacha extras
old-id: I-16
closed: 2026-11-19
commits: [eab5a96, 5725d6a]
---

The gacha top's history popup lists the account's past pulls and replays one. Every pull is now kept (the newest 100 by default, up to 1000, `history_size` in `rules/gacha.toml`), listed by the page `GachaHistory` and replayed by `GET gacha/result/<id>`, as in the capture of 2026-11-16. Not tried in the game yet.

The real server showed 50 entries; 100 and the option of 1000 are your decision (2026-11-19), and how the client copes with a very long list is untried. The entry's banner is slimmed down to the fields the client reads. Details in `server/docs/43-gacha.md`. The newer banner list and the free daily pull (the other half of the old issue) are issue 055.
