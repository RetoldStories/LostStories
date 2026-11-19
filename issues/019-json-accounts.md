---
title: Store accounts as JSON files
type: Task
state: closed
labels: [component:offline-server]
closed: 2026-11-16
commits: [e8ba5cd]
---

One JSON file per account replaces the sqlite database, readable and
editable by hand. A file edited while the server runs is read again.
Existing accounts were copied over.
