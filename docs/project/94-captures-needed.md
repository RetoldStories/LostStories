# Captures still needed

This page lists the open issues that wait for captured game data, and what each one still needs. It is a snapshot of 2026-12-04, rescanned from `issues/` after the contributor import of that day; the register [Open issues](92-issues.md) stays the authority on status. A capture needs the user's explicit OK each time, and contributors can supply many of them (see [Work for humans](93-human-work.md)).

| ID | Issue | Still needs | State |
|---|---|---|---|
| I-022 | [Account creation and the tutorial](../../issues/022-tutorial.md) | Capture of the real tutorial. Fresh users are blocked without it. | Biggest gap |
| I-034 | [Battle data for quests without a capture](../../issues/034-battle-data-gaps.md) | Enter-and-retire captures of the remaining quests. 1,323 battle quests are covered since 2026-12-06 (main story all but `310204`, side and entangle quests complete); the open ones are 696 challenge quests and 9 others ([Missing battles](95-missing-battles.md)). | Mostly done |
| I-037 | [First-clear reward `LIMIT_BREAK_RANK_3`](../../issues/037-first-clear-rank-reward.md) (sub-issue of I-034) | Full wins of first clears, to confirm the reward is for completing all missions. | Inferred only |
| I-038 | [Training room bonus and odds](../../issues/038-training-room-bonus.md) | Many collects, including some with a room bonus of 1 or more: settles whether the bonus affects experience, the GREAT/EXCELLENT odds and the drop rule. | Guesses |
| I-039 | [Rates of other banner types](../../issues/039-gacha-banner-rates.md) | Pulls on pick-up and step-up banners, a new pilot of an unowned character, a new bonus KMF, and paid Sakuradite and ticket pulls. | Guesses |
| I-041 | [Real exchange and present box answers](../../issues/041-exchange-present-box-answers.md) | One gacha exchange and one present receive: the real answers and the real comment text. | Comment text made up |
| I-042 | [Story events of five expedition ids](../../issues/042-expedition-story-events.md) | Captures of those expeditions, or more research in the master data. | Five ids unmapped |
| I-050 | [Battle drop rates](../../issues/050-battle-drop-rates.md) (sub-issue of I-034) | Skips of cleared main story and event quests. Daily quests are measured (25 percent of enemies drop, crystals to badges 65:35). | Guesses for story and events |
| I-051 | [Enemy skills of quests](../../issues/051-battle-enemy-skills.md) (sub-issue of I-034) | `battle/start` of more quests; enemy skills come only from there. | Unverified: the issue says 5 quests, the 2026-12-04 import probably added many |
| I-056 | [Weakened retry charge](../../issues/056-verify-weakened-retry.md) | One weakened retry on a main story quest at NORMAL difficulty. | Needs the user's OK for each capture |

Not checked yet (unverified): how many quests still lack battle data after the 2026-12-04 import, and how many of the 611 carry enemy skills or drop data. That would narrow I-034, I-050 and I-051. I-042, I-050 and I-051 can also be settled from existing data or by contributors.
