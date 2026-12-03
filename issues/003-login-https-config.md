---
title: Add login, HTTPS and a TOML config
type: Feature
state: closed
labels: [component:offline-server]
milestone: Server foundation
closed: 2026-11-13
commits: [f4ccf81]
---

Players log in to a persistent account store, so the game can tell a new
account from an existing one. The server serves HTTPS on a configurable
address, which the unmodified game needs. Settings moved from the command
line into `server.toml`.
