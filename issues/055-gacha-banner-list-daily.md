---
title: Add the newer banner list and the free daily pull
type: Feature
state: closed
labels: [area:gacha, component:offline-server]
closed: 2026-12-02
commits: []
---

The free daily pull and the free event 10-pull (banner 1804, 20 stock pulls, one a day) work now: the banner list already holds 1804 since the master data of 2026-11-17, and the server swaps the single pull of banner 1001 for the daily pull until it is drawn (resets at 00:00 Japan time). Not tried in the game yet. Spec: [Gacha](../server/docs/43-gacha.md), the daily and stock pulls.

Built from `local/work/captures/event1740.flows` and the client code, with the server at 0.7.0: the rule `daily_pulls` in `rules/gacha.toml`, `gacha.offered` (kinds per account), `gacha.refresh` (the stock rows, called when a page asks for `userGachaKindList`) and the checks in `gacha/draw`. The daily pull is noted in `gameUser.freeGachaAt`, as the real server does (captures of 2026-11-17 and 2026-12-02). Split off from the old gacha issue I-023 on 2026-11-19; the commits are added when the work is committed.
