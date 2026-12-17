---
title: Add expeditions
type: Feature
state: closed
labels: [component:offline-server, area:expeditions]
milestone: Playable offline
closed: 2026-12-17
commits: [f51a598]
---

Let the player send pilots on expeditions: start, return, skip and skip all (`expedition/area/start`, `return`, `skip`, `skipAll`). The server answers none of them. The master data has the areas and rewards (`expeditionStageRewardList`); the five ids without a story event are I-042.

**Built 2026-12-06 (server 0.13.0, not tried in the game yet):** all four actions, the stage battles (the carried HP, the stage rewards) and the expedition pages, for the permanent areas 183 to 188. `start`, `skip` and the battles of area 188 follow the contributor's recording of 2026-12-06; `return` (a retire: the run is reset, no payment, no sortie back) and `skipAll` (pays every stage not yet cleared in the run, the client's call for event areas) follow a contributor's description. Spec: [Expeditions](../server/docs/53-expeditions.md).

Open: the event areas (their own sortie counts, open conditions), the 300 areas without an area object, subscription sorties, the forced return, the mission counts of expedition battles, and a recording of `return` and `skipAll`. Found 2026-12-06.

**Closed 2026-12-17:** built for areas 183 to 188, not tried in the game. Leftovers (event areas, the 300 areas without an area object, subscription sorties, forced return, mission counts) go to new issues in the Server repository.
