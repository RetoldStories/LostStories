---
title: Add continuing a lost battle
type: Capture
state: open
status: Waiting for data
labels: [area:battles, component:offline-server]
milestone: Playable offline
parent: 034
old-id: I-35
---

The game lets a player continue a lost battle (`retryWeakenedData`, `isRetryWeakened`). We know neither its costs nor its action, and our `battle/start` leaves it out.

A capture of a retry would show both.
