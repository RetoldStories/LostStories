---
title: Verify the weakened retry's charge
type: Capture
state: open
status: Waiting for data
labels: [area:battles, component:offline-server]
---

Our server charges one `RETRY_KEY`, or else 50 Sakuradite, once in `battle/end` when the client reports `isRetryWeakened`. That is a guess; no retry was ever captured. One captured weakened retry on a main story quest at NORMAL difficulty would show the real charge.

To check in that capture: whether the charge comes in `battle/end` or in a request of its own, whether a lost retried run is charged, which currency is taken first, whether `EXTRA_MONEY` counts as free Sakuradite, and whether the rewards or the first-clear rank change after a weakened clear. Follows from issue 043. A capture needs your explicit OK first.
