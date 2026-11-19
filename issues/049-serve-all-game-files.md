---
title: Serve all game files from the server's own data
type: Feature
state: open
status: On hold
labels: [component:offline-server, component:build]
old-id: I-31
---

Shelved on 2026-11-18. Your goal: duplicate data on the player's PC is fine. The server would serve all game files from one content folder it builds itself, instead of paths into `work/` and `LocalLow`.

`offline-server prepare` would build the folder (catalogs, file list, `raw_data`, bundles, web app, lists, quests); contributed game files (`store/game/`) would be served when they match the file list. Open: whether Unity's cached bundles (`__data`) can be served as they are (unverified); the bundle downloader does not trust our CA (see `offline-server/docs/31-boot-sequence.md`); and whether the database then holds all data as text files or SQLite (together with the rules as CSV, issue 027).
