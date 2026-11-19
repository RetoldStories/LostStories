---
title: Add a BepInEx plugin that redirects the game
type: Feature
state: closed
labels: [component:plugin]
closed: 2026-11-13
commits: [1cd1bde, cd5c54a]
---

A BepInEx plugin (`plugins/CglsRedirect`) swaps the game's server host for
ours inside the game, so no hosts-file or other system change is needed.
The plugin lives in its own top-level `plugins/` folder, apart from the
server. Tested in the VM.
