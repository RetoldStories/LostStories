---
title: Run the web app's clock on Japan time
state: open
labels: [server]
register: I-26
---

Outside Japan the client shows some times in the device's zone and assumes
Japan time elsewhere. The server should inject a script before
`js/system/replacement.js` that runs the web app's clock on Japan time, and
bump the file's version stamp so the web view reloads it.
