---
title: Add a stand-in web server for the game
type: Feature
state: closed
labels: [component:offline-server]
closed: 2026-11-08
commits: [459b834, 5b22f19]
---

A local Python server that answers the game in place of the real one, so we
can see which requests the game makes without contacting the real server.
First-run wire models give the page route the shape the web app reads,
derived from cached responses without copying account values.
