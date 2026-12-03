---
title: Move game rules into editable files
type: Feature
state: closed
labels: [component:offline-server]
milestone: First playable screens
old-id: I-27
closed: 2026-11-17
commits: [38a8e52]
---

Gacha rates, training odds, stamina values and the fixed user's starting
data are default TOML files in `server/rules/`, one per topic; the
code has no defaults. Changes go into the server's database (`[database]`),
which holds only what differs from the defaults (rule values, pilot and KMF
fields) plus the accounts. Files are read again when they change. Breaking:
`[server] accounts` became `[database] path`. Not tested in the game yet.
