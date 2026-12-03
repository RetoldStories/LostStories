---
title: Log to the console and a rotating file
type: Feature
state: closed
labels: [component:offline-server]
milestone: Server foundation
closed: 2026-11-13
commits: [5efd877]
---

Every request and the client's own error reports are logged to the console
and to a rotating log file, so test runs can be checked from the file
instead of pasted console output.
