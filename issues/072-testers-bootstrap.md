---
title: Let testers build the server's data without recordings
type: Bug
state: open
status: On hold
labels: [component:build, component:docs]
milestone: First public release
---

A tester who follows the README runs `cargo manager bootstrap`, and the run stops at the `battles` step: `battles`, `training` and `gacha` build their data only from recordings, which testers do not have, and the first step that fails stops the run. So the tester also gets no training rooms, a guessed gacha pool without the real rates, and no download file list, although the file list comes from their own game folder. Read from the code on 2026-12-07, not run.

Shelved on 2026-12-08 (your decision) while the repository split is planned ([Repository split](../docs/project/96-repository-split.md)), since `bootstrap` moves to `cgls` there.

**What a tester sees** (from the server's code): no battles without the battle data we send; the log line "no training data: rooms not offered" and a training screen without rooms; gacha pulls from a pool the server infers, not the real one; and a "not found" for the game's download check at start, with an unknown effect on the game (unverified).

**Options:**

1. Docs only (recommended on 2026-12-08): `TESTING.md` tells testers to run only the steps they can build (`cargo manager bootstrap webapp web-files quests challenges expeditions filelist`), and the data zip gets `training.json` and `gacha.json` next to `battles.json`, after checking both for account data. A line in README step 5 says the same for everyone else.
2. Code: a step without input is skipped with a message instead of stopping the run. Short-lived, since `bootstrap` leaves the manager with the split.
