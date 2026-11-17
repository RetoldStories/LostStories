---
title: Add login, HTTPS and a TOML config
state: closed
labels: [server]
closed: 2026-11-13
commits: [df47a2a]
---

Players log in to a persistent account store, so the game can tell a new
account from an existing one. The server serves HTTPS on a configurable
address, which the unmodified game needs. Settings moved from the command
line into `server.toml`.
