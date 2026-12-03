---
title: Build the server with hatch, uv and ruff
type: Task
state: closed
labels: [component:build, component:offline-server]
milestone: Server foundation
closed: 2026-11-13
commits: [3c3a0a1, b0a3bfb]
---

The server is a hatch project using uv, with separate default, lint and test
environments and a lock file. Each tool reads its own config file. The code
is formatted with ruff (`hatch fmt`).
