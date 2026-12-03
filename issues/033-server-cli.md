---
title: Give the server its own command line
type: Feature
state: closed
labels: [component:build, component:offline-server]
milestone: Battles and gacha extras
closed: 2026-11-18
commits: [b77f631, e566594, 9ebcef5, 468a5c5, d012f55]
---

Everything that runs or builds the server goes into the server's command
line, so setting up a server needs no other tool and a later rewrite (Rust
with clap is the likely target) ports one CLI:

- `offline-server serve`: start the server (before: no subcommand)
- `offline-server prepare [STEP...]`: build the data the server reads from
  local copies only, paths from `server.toml` (`[prepare]` in, `[content]`
  out); steps webapp, web-files, quests, training, gacha, filelist (before:
  `cgls server webapp|web-files|quests|training|gacha`, `cgls game filelist`)
- `offline-server certs [HOST...]`: local CA and the server's certificate
  (before: `cgls server certs`)

The server reads the model kinds from the web app's storageKey.js instead
of models.tsv. The test VM commands stay in cgls.
