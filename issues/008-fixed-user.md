---
title: Serve a fixed user with minimal data
type: Feature
state: closed
labels: [component:offline-server]
milestone: First playable screens
closed: 2026-11-15
commits: [b2148e6]
---

One ready-made account with made-up starter data serves every request
(`[login] fixed_user`), so the main menu can be reached before account
creation and the tutorial exist. Pages read the account models from the
store.
