---
title: Add the KMF actions
type: Feature
state: open
status: Backlog
labels: [component:offline-server, area:training]
milestone: Playable offline
---

Let the player enforce, develop and manage knightmare frames. The server answers none of the `knightmareFrame`, `knightmareFrameCustomize`, `knightmareFrameKey` and `knightmareFrameCollection` actions (about 18: favorite, protect, dismantle, colors, carry in and out, development start, skip and receive, customize unlock and select, customize revision, key disassemble, collection archive view).

The captures of 2026-12-06 (`local/work/captures/level2/`) hold `knightmareFrame/carryIn`, `carryOut`, `dismantle` and `development/start`, and `knightmareFrameCustomize/enforce/revision`; `local/work/captures/pilot/` adds `knightmareFrame/color` (the colour as `customColorR`, `G` and `B`, sets `useCustomColor`, takes `KMF_COLOURING_BOTTLE` and `KMF_COLOURING_SPRAYGUN`); the master lists `knightmareFrameList` and `knightmareFrameCustomizeList` hold the costs. Found 2026-12-06 when comparing the game's endpoints with the server's.
