---
title: Answer money/init
type: Feature
state: closed
labels: [component:offline-server]
milestone: First playable screens
closed: 2026-11-15
commits: [94020ce, 0f5e84f]
---

The menu sends `money/init` on every visit. The server answers with an
empty product list, which the PC client ignores, and a test checks that the
server registers the action. Tested in the VM.
