---
title: Add the newer banner list and the free daily pull
type: Feature
state: open
status: Ready
labels: [area:gacha, component:offline-server]
---

The saved banner list is older than the game: banner 1804 (the free event 10-pull, `RARE10`) is missing, and newer banners also have a free `DAILY` pull. Add them from the captured answers.

The captures are `local/work/captures/event1740.flows` (one `RARE10` pull on banner 1804 and one free `DAILY` pull; the daily pull's answer carries `gameUser`, which records the pull's time, inferred) and `local/work/captures/gacha-rates/`; they are not analysed or built yet. The free daily pull would cost nothing and reset at 00:00 Japan time once per day (a guess, your decision, 2026-11-19). Split off from the old gacha issue I-023 on 2026-11-19.
