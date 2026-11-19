---
title: Find the gacha piece animation crash
type: Bug
state: open
status: Ready
labels: [area:gacha, component:game-client, component:offline-server]
milestone: Playable offline
old-id: I-15
commits: [1c48898]
---

The game's piece animation crashed rarely with a `NullReferenceException` in `GachaPiecePickSequence.PlayAsync` (1 in 18 pulls in the last test, after our first fix). The cause is unknown.

The exception is thrown in the game client, but our server's data may trigger it. Reading the decompiled method suggests a client timing problem (a skip or leaving the scene while the animation waits); this is inferred, not verified. Since 2026-11-19 the server logs one line per pull with the animation values, so a crash can be matched to its pull. Next: a VM pulling session, then compare the server log with the client's `Player.log` stack trace. If it only happens when skipping, close this as a client bug. Also to check: the server picks `direction1` at random, while the real server probably ties it to the best card's rarity.
