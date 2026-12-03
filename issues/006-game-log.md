---
title: Forward the game's log to the server
type: Feature
state: closed
labels: [component:plugin, component:offline-server]
milestone: Server foundation
closed: 2026-11-14
commits: [872a330, 7a825df]
---

The plugin sends the game's own log to the server over HTTPS, and the
server writes it to `data/game.log`, with errors also on the console. The
test VM cannot copy files back to the host, so this is how the game's
errors reach us. The plugin is now built from the BepInEx 5 template and
split by class. Tested in the VM.
