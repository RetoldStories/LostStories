---
title: Add the KMF actions
type: Feature
state: closed
labels: [component:offline-server, area:training]
milestone: Playable offline
closed: 2026-12-17
commits: [5e0b96b, 431451d]
---

Let the player enforce, develop and manage knightmare frames. The server answers none of the `knightmareFrame`, `knightmareFrameCustomize`, `knightmareFrameKey` and `knightmareFrameCollection` actions (about 18: favorite, protect, dismantle, colors, carry in and out, development start, skip and receive, customize unlock and select, customize revision, key disassemble, collection archive view).

The captures of 2026-12-06 (`data/sources/captures/level2/`) hold `knightmareFrame/carryIn`, `carryOut`, `dismantle` and `development/start`, and `knightmareFrameCustomize/enforce/revision`; `data/sources/captures/pilot/` adds `knightmareFrame/color` (the colour as `customColorR`, `G` and `B`, sets `useCustomColor`, takes `KMF_COLOURING_BOTTLE` and `KMF_COLOURING_SPRAYGUN`); the master lists `knightmareFrameList` and `knightmareFrameCustomizeList` hold the costs. Found 2026-12-06 when comparing the game's endpoints with the server's.

**Step 1 built 2026-12-06 (server 0.14.0, not tried in the game yet):** carry in and out, dismantle, development start, colour (and use or not use), the flags (favorite, protect), part select, unlock and revision, plus the KMF mission beans; spec `server/docs/54-kmf.md`. The part `strength` is approximate (exact for 63% of 757 captured rows, mean error 4.0, worst 176). **Step 2 built the same day from the client code, no captures:** `development/skip` and `receive`, `knightmareFrameKey/disassemble`, `knightmareFrameCollection/archive/view`. Still open: the price of skip, the real rows after receive and the disassemble rate are unverified; `knightmareFrameCollection/archive` was not built.

**Closed 2026-12-17:** built, not tried in the game. Leftovers (unverified skip price, rows after receive, disassemble rate; `knightmareFrameCollection/archive` not built; approximate part strength) go to new issues in the Server repository.
