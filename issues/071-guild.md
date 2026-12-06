---
title: Add the guild
type: Feature
state: open
status: Backlog
labels: [component:offline-server]
milestone: Playable offline
---

Let the player open the guild screens: the guild home, the chat, the item requests, the guild skills and the six guild missions. The server answers none of them today, and the guild mission beans stay at 0 ([Missions](070-missions.md)).

**Recorded 2026-12-06** (18 calls, no guild management; spec [Guild](../server/docs/55-guild.md)): `page/GuildTop`, `chat/list`, `chat/send`, `page/GuildItemRequestTop`, `guild/itemrequest/doRequest`, `page/GuildSkillTop`, `page/GuildMissionTop`. Nothing is built.

Open, and the decisions this needs from you:

- A guild of one (the player leads it alone) or a fixed fake guild with made-up members. The guild missions count the whole guild, so with a guild of one every count equals the player's own.
- A `bootstrap` step that collects the six mission definitions and the seven skills from the recordings, like the other mission lists.
- Not recorded, so they need a capture or a decision: joining, leaving and management, the greeting action, receiving a mission reward, buying a skill, answering another member's item request, and the list of requestable items.
- Counting the guild beans (`GUILD_LOGIN`, `GUILD_REQUEST`, `GUILD_QUEST_CHALLENGE_2`, `GUILD_DAILY_QUEST_DAILY_COUNT`, and the player's `GUILD_ITEM_REQUEST` and `GUILD_GREETING_*`) once the guild exists.

Found 2026-12-06.
