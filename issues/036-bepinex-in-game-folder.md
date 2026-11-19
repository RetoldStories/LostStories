---
title: Decide where BepInEx and XUnity are installed
type: Decision
state: open
status: Waiting on you
labels: [component:plugin, area:translation]
milestone: Translation
parent: 028
old-id: I-4
---

BepInEx and XUnity are installed only in the test VM's copy of the game. Decide whether they should also go into this PC's game folder.

Installing there changes the real game folder (`D:\Games\codegeass`), which is otherwise read-only for us, so it needs your explicit approval. See `docs/tooling/53-bepinex.md`.
