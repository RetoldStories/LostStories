---
title: Add a generic helper for game actions
type: Task
state: closed
labels: [component:offline-server]
milestone: First playable screens
closed: 2026-11-15
commits: [10e7571]
---

About 150 POST actions share one contract: change some account rows and
answer with only those rows, in one step. One helper (`@action`) does this,
so each handler holds only its own rules, and the answer has the shape the
real server sends.
