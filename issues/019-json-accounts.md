---
title: Store accounts as JSON files
type: Task
state: closed
labels: [component:offline-server]
milestone: First playable screens
closed: 2026-11-16
commits: [25c8d70]
---

One JSON file per account replaces the sqlite database, readable and
editable by hand. A file edited while the server runs is read again.
Existing accounts were copied over.
