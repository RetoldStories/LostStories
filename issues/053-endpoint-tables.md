---
title: Refresh the web endpoint tables
type: Task
state: closed
labels: [component:tooling]
milestone: Battles and gacha extras
old-id: I-7
closed: 2026-11-19
commits: [4392d53]
---

The tables in `local/work/server/offline` were thought to be older than the web app files. They were rebuilt with `cgls server endpoints` over the merged web root (180 JS files): five of six tables were byte-identical to the old ones (211 endpoints, 157 with a caller, 66 pages, 72 models), so the web app code did not change. Only `web_modules.tsv` changed: its `in_cache` column checks files next to the JS folder, and the old run had no `css` and `template` folders beside it. Now 387 yes and 70 NO (the `test` and debug files).
