---
title: Add quests
type: Feature
state: closed
labels: [area:quests, component:offline-server]
milestone: First playable screens
old-id: I-6 (shared with 031)
closed: 2026-11-17
commits: [4063dc3, 751ec94]
---

The quest screens get their quest and chapter rows. Main story quests open
by the game's own conditions (the quest and story episode before them),
and story episodes can be watched and finished (`quest/story/end`), paying
50 free currency the first time. The fixed user starts cleared up to a
quest set in its rules. Quest and chapter definitions are collected from
the web cache and the captures. Battles are issue 031. Not tested in the
game yet.
