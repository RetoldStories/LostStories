---
title: Run the web app's clock on Japan time
type: Feature
state: open
status: Backlog
labels: [component:offline-server, component:game-client]
old-id: I-26
---

Outside Japan the client shows some times in the device's zone and assumes
Japan time elsewhere. The server should inject a script before
`js/system/replacement.js` that runs the web app's clock on Japan time, and
bump the file's version stamp so the web view reloads it.

This is the same injection point as for translating web text (issue 028). Planned on 2026-11-16, for later.
