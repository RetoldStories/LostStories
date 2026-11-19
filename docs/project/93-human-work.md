# Work for humans

This page lists the work that people do and the agent does not: translation, collecting game data from real play, and the battle details the real server only sends during a battle. The agent builds the tools and the server that use the results, but does not chase these questions itself. Your decision, 2026-11-19.

## What is done by humans

- **Translation.** A human translator works offline and locally, and the text is loaded into the game by our own plugin. No machine translation (2026-11-08). On hold ([Translation](../game/20-translation.md)).
- **Collecting game data.** What our own web cache and files lack is sent in by other players with the contributor program, or captured from real play with your OK ([Sharing game data](../introduction/61-sharing-game-data.md), [Capturing for contributors](../introduction/60-capturing-for-contributors.md)). How they send it to you is open (I-035).
- **Battle details that only come with a battle.** The real server sends these during a battle, so they can only be captured by playing it:
  - the enemy units of each wave and their battle values (also the gap I-034),
  - the enemy skills, which only `battle/start` carries (was I-051),
  - the drop rates, which the server never sends, and the meaning of `efficiency` in `questDropLotteryInfoList` (was I-050). Settling them takes many runs of one quest.

## What this means for the agent

- I-050 and I-051 are closed in the [register](92-issues.md) as handed to humans (2026-11-19). The agent does not work on them and does not ask for captures for them.
- Until people supply the data, the server keeps its guesses: one enemy in three carries a drop, picked with equal weight ([Battles](../../offline-server/docs/47-battles.md)); enemy skills come only from captured `battle/start` answers.
- When a capture or a contribution arrives, the agent merges it and updates the docs and the rules. I-034 (quests without a captured battle) stays open for that reason.
