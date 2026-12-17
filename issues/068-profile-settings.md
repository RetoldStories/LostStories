---
title: Add the profile and account settings actions
type: Feature
state: closed
labels: [component:offline-server]
milestone: Playable offline
closed: 2026-12-17
commits: [bfad27c, ec35606]
---

Let the player change their profile: name, comment, sex, birthday, emblem, BGM, favorite pilot, the my-page display and the home KMF, and mark the announcement as read. The server answers none of the 14 `gameUser` actions, so the game gets an empty answer and nothing changes.

**Built 2026-12-06 (12 of 14, server 0.15.0, not tried in the game yet):** all but `review/reject` and `initialize`, read from the web app code; no real call was captured. Spec: [Profile settings](../server/docs/52-profile.md). `review/reject` has no caller in the client and was left out on purpose (notes and the reroll idea on the spec page); `initialize` belongs to the tutorial work.

The actions and their payloads are in [Actions](../server/docs/33-actions.md); the answers are the changed `gameUser` object (and `user` for the name and birthday). Found 2026-12-06.

**Closed 2026-12-17:** 12 of 14 actions built, not tried in the game. `review/reject` left out on purpose; `initialize` belongs to the tutorial (I-022).
