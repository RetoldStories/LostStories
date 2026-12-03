---
title: Answer in Japan time
type: Bug
state: closed
labels: [component:offline-server]
milestone: First playable screens
closed: 2026-11-16
commits: [e6b66d2]
---

All server times are sent in Japan time (+09:00), as the real server does.
With UTC times the client's "today" was a day behind between 0:00 and 9:00
Japan time.
