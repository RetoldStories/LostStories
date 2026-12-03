---
title: Add the weakened retry of a lost battle
type: Feature
state: closed
labels: [area:battles, component:offline-server]
milestone: Battles and gacha extras
parent: 034
old-id: I-35
closed: 2026-11-19
commits: [cef9abe]
---

The game lets a player continue a lost battle with weakened enemies (`retryWeakenedData`, `isRetryWeakened`). Our server now sends the retry's costs in `battle/start` and charges one retry item, or else 50 Sakuradite, once in `battle/end`. Not tried in the game yet.

What the game's code and the captures show (2026-11-19): a plain retry after a loss runs only in the client, never costs anything and can be repeated without limit (your experience, at least on extra battles; the code agrees: no server call). Only the weakened retry costs: it is offered on main story quests at NORMAL difficulty only, makes the enemies' HP 10 percent, and costs 1 `RETRY_KEY` or else 50 Sakuradite, shown by `playerData.retryWeakenedData` of `battle/start` (the 6 captured starts have it: 16 keys, 1, 10 paid, 44,320 + 2,300 free, 50). The client makes no request when the retry is confirmed; the server only sees `battleResult.isRetryWeakened` in `battle/end`, so that is probably where it charges (inferred). After a weakened retry the client offers "stay easy" retries without a cost.

The charge is a guess (your decision, 2026-11-19: once, also if the retried run is lost again, free Sakuradite first); rewards stay unchanged. The real charge is issue 056. See `server/docs/47-battles.md`.
