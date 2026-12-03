---
title: Add the daily login bonus
type: Feature
state: closed
labels: [area:login, component:offline-server]
milestone: Daily content and shop
closed: 2026-11-28
---

The first menu page of a day is a login: the player gets today's reward from
a weekly table and, when the number of days played reaches a milestone, the
total bonus. The weeks change on Monday 0:00 Japan time and take the tables
`A1` to `A4` one after another; only days with a login count.

Built from the 2026-11-16 capture and the master lists. The rewards go
straight to the account (your decision); the order of the patterns after `A2`
is a guess. The comeback, start dash, campaign, lottery and birthday bonuses
are not built. Not tried in the game yet. Spec:
`server/docs/49-login-bonus.md`; code:
`server/prototype/src/offline_server/login.py`.
