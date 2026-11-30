---
title: Battle data for quests without a capture
type: Capture
state: open
status: Waiting for data
labels: [area:battles, component:offline-server]
milestone: Playable offline
old-id: I-34
---

`battle/start` needs the quest's waves and its enemies' battle values,
which only the real server's answer carries. Today 39 quests have them (ids in
`battles.json`: a few main story and EXTRA quests, the story event 917001 to
917003 and the daily quests 510001 to 519003; the last two, the EXTRA quests
422205 and 423205, came from a contributor's recording on 2026-12-03); the
others are refused. Fill them in from more captures,
which only the real server's answer carries. Today 31 quests have them (2 of
the main story, 3 events, 26 of the 30 daily quests); the others are refused. Fill them in from more captures,
which only the real server's answer carries. Today 35 quests have them (2 of
the main story, 3 events, all 30 daily quests); the others are refused. Fill them in from more captures,
or generate waves from the quest object (enemy types, bases, enemy count).
See `server/docs/47-battles.md`.

Your decision, 2026-12-03: most battles are skipped and only a few are played out completely, to learn drop rates and rewards (037, 050); battle data from a retired or partial run is enough to open a quest, so a recording does not need a result or drops for this issue. Your decision, 2026-11-18: the missing quests are filled in later. The server refuses `battle/start` for them meanwhile. Sub-issues: the reward guess (037), continuing a lost battle (043), drop rates (050) and enemy skills (051).
Your decision, 2026-11-18: the missing quests are filled in later. The server refuses `battle/start` for them meanwhile. Daily quests: only `515001` to `515003` and `516002` are missing (their types had no clear left when recorded; record them after 0:00 Japan time or after buying extra clears). Sub-issues: the reward guess (037), continuing a lost battle (043), drop rates (050) and enemy skills (051).
Your decision, 2026-11-18: the missing quests are filled in later. The server refuses `battle/start` for them meanwhile. Daily quests: the last four (`515001` to `515003`, `516002`) were captured on 2026-11-29 (`local/work/captures/battle3/`), so every daily quest has its data now. Sub-issues: the reward guess (037), continuing a lost battle (043), drop rates (050) and enemy skills (051).

Recorded 2026-11-30 (`local/work/captures/battle_ch1/`): entering a battle and retiring is enough to capture a quest, because `battle/start` carries the whole `questData`; the retire sends `battle/end` with `RETIRE` and the server answers only `resultCode` and `currentTime`. Contributors are to be asked to do that for as many quests as possible (README and guide 60 not rewritten yet). `101101` and `412101` are not in `battles.json` yet (`prepare battles` not run).
