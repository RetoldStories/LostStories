---
title: Add pilot enforcement
type: Feature
state: closed
labels: [component:offline-server, area:training]
milestone: Playable offline
closed: 2026-12-06
commits: []
---

The compose screen's pilot actions work now (server 0.10.0, not tried in the game yet): experience items, trust items, limit breaks, features, revisions, and the favorite and archive flags. Spec and what is not built: [Pilot enforcement](../server/docs/50-cards.md).

Experience, revision and limit break follow the two captures of 2026-12-06 (24 revisions, 20 experience calls and 4 limit breaks of 12 pilots), replayed as tests against the real master data: levels, stats, `revisionClass`, items and the attribute rank match; strength is within 2 percent. Trust follows the game's own trust screen (50 points per item, 100 to 250 points per rank; your decision, 2026-12-06; not captured). Features are built from the master data and the web app code. The rocket conversion (`card/disassemble/limitBreak`) and the costume actions (I-059) were added the same day from a third capture.
