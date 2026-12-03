---
title: Type the server strictly
type: Task
state: closed
labels: [component:build, component:offline-server]
milestone: First playable screens
closed: 2026-11-16
commits: [87b5ded]
---

The server passes basedpyright in strict mode, so its data shapes are
explicit for the planned rewrite in another language. Three training
actions that crashed on a text body now answer an error popup.
