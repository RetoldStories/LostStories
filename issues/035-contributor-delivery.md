---
title: Decide how contributors send in their data
type: Decision
state: closed
labels: [component:tooling, state:human-work]
milestone: First public release
closed: 2026-12-06
old-id: I-3
---

Other players can collect game files and game data with the contributor program. Your decision, 2026-11-29: they upload `send-me.zip` to a file hoster of their choice (for example MEGA or MediaFire) and send the download link to the maintainer; the guides, the package README, the collector's final note (0.2.1) and the setup script's reminders (0.1.1) say so. Still open: the channel the link goes to (a Discord thread, a GitHub issue or an address), which the guides still call "the maintainer", and who merges what arrives.

The program packs only what we lack and never account data (`docs/introduction/60-capturing-for-contributors.md`, `61-sharing-game-data.md`). The open part is the delivery channel (for example a GitHub issue attachment, a file host, or an address) and who merges what arrives. Waits on your decision.

**Closed 2026-12-06 (your decision):** contributors upload `send-me.zip` to a file hoster and send the maintainer the download link; that is the whole delivery channel, nothing more is needed. The maintainer imports the package (contributor-import skill).
