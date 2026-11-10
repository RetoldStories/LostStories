# Web files, fetch log and cache history

Date: 2026-11-09 (moved here from the API analysis). Audience: you and Claude. Related: [API analysis](41-api-analysis.md), [Missing files audit](14-missing-files-audit.md), [Backup and private data](91-backup-and-privacy.md), [Menus and master data](22-menus-and-master-data.md).

This page is the record of **where the web app files came from** and of **every request sent to the game's server**. The analysis itself is in the [API analysis](41-api-analysis.md).

## Current state (verified 2026-11-09)

- **The web app code is complete locally:** 180 of 180 JS modules, 138 of 138 templates and 69 of 69 CSS files named in `system/replacement.js` (test-only files excluded). The files come from the web cache (`work/webapp/app/web`) and from the server (`work/fetched/web`). The only other key without a file is the stray `template/compose/ComposeKmf.html.rej`.
- **Images:** all 1,652 images that were cached before the cache was cleared are local again: 988 recovered from the cache copies (`work/cache-web/web/`), 661 fetched again, 3 already fetched. 21 images answer 403 on the server and do not exist (list below).
- **Not local, not needed or not available:** see [Missing files audit](14-missing-files-audit.md).

### Every request sent to the game's server

All are plain anonymous `GET` requests to `https://app.lost-stories.net/web/...`, no account headers, never in parallel, 2 to 3 s apart, started with a handful and stopped on errors (your rules). The counts of the first day are approximate.

| When | What | Requests | Result |
|---|---|---|---|
| 2026-11-08 | Maintenance screen: 3 files, then `maintenance.json` and one image | 5 | all 200 |
| 2026-11-08 | 18 single files (templates, JS, CSS) | 18 | all 200 |
| 2026-11-08 | Images, stopped on request at queue line 115 | about 115 | 108 x 200, 8 x 403 |
| 2026-11-09 | 61 JS, template and CSS files, 433 images | 494 | 483 x 200, 11 x 403 |
| 2026-11-09 | `json/announcement/announcement.json` | 1 | 200 |
| 2026-11-09 | 661 images again, after the cache was cleared | 661 | all 200 |
| 2026-11-09 | Debug files `css/test/Backdoors.css`, `js/test/Backdoors.js` | 2 | both 403, run stopped |
| 2026-11-10 | Announcement images, first test batch (`image/announce/announce_event_1660*.webp`), then stopped, see below | 5 | all 200 |
| | **Total** | **about 1,305** | no 429, no 5xx |

## Fetch log

### Early test fetches (2026-11-08, with your OK)

Three plain `GET` requests, 2 s apart, saved under `work/fetched/web/`. All three answered **HTTP 200** (`js/top/Maintenance.js` 2,338 bytes, `template/user/Maintenance.html` 2,393 bytes, `css/user/Maintenance.css` 6,405 bytes). **The server serves static web files to an anonymous client.**

What the files show (verified by reading them):
- The screen needs one **more** file that is not in `system/replacement.js`: `text!json/maintenance/maintenance.json` (a `message` field, and `enabledDownload` is read from the page JSON). So `replacement.js` is **not** a complete file list, and other screens may load unlisted JSON too.
- It calls no `/api/` endpoint except the standard `user` and `gameUser` page models.
- Images: 6 of 7 were already cached. Only `image/maintenance/logo_title.webp` was missing.

Second request: `json/maintenance/maintenance.json` (358 bytes, only a `message` field with the maintenance notice in HTML) and `image/maintenance/logo_title.webp` (81,180 bytes). The Maintenance screen was complete locally after that. `enabledDownload` is not in this JSON, it comes from the page response.

Third batch: **18 single files**, 3 s apart, all **HTTP 200**, about 250 KB, saved under `work/fetched/web/` (list in `work/offline/batch2.txt`): 12 templates (quest and event detail popups, gimmick, guild member, pilot rank, announcement, help), 4 JS (`ShopListView`, `AnnounceView`, `DummyArray`, `jquery_old`), 2 CSS.
- None of the 18 loads a `text!` file that is not already local, so the `maintenance.json` case looked like an exception (the later 61-file batch confirmed this, see below).
- `js/deck/DummyArray.js` is **sample data** (dummy pilots and decks with made-up values, 65 KB). It is a ready-made example of what the client expects for pilot and card objects, useful as a fixture for the offline server.

Image fetch (queue `work/offline/image_queue.txt`, 408 `.webp` paths, chunks of 25): **stopped on request** at queue line 115. **108 images downloaded** (about 0.8 MB, `work/fetched/web/image/`), **8 answered HTTP 403** and were skipped (`work/offline/image_403.txt`). The 403s are files that are not on the server (neighbouring files in the same folders downloaded).

### Bulk fetch of the missing web files (2026-11-09, with your OK)

61 JS, template and CSS files (events, guild search, founding and apply list, tutorial, arena result, birthday, ban, new version): **61 of 61 HTTP 200**, saved under `work/fetched/web/`. 433 images in the same run: 422 HTTP 200, 11 HTTP 403. The 56 web files of the main run were 1.86 MB.

- **Dependency check of the 61 new files (offline):** every `text!` file and every JS `define` dependency is local. No new unlisted JSON.
- **Recount (verified, `fileTimeStamp` in `system/replacement.js` against `work/webapp/app/web` and `work/fetched/web`):** 180 of 180 JS, 138 of 138 templates, 69 of 69 CSS local.
- **The image queue grew** from about 300 to 433 because the new files reference about 240 more images.
- **`json/announcement/announcement.json`** (1 request, HTTP 200, 700,786 bytes, 125 announcements, public) saved as `work/fetched/web/json/announcement/announcement.json`. It names 201 images that are not local (`image/announce/*` 198, `image/item/event/*` 3), not fetched.
- **Debug files:** `css/test/Backdoors.css` and `js/test/Backdoors.js` both answered **403**, so the server does not serve the 79 debug and test files (template untested, the other 77 were never requested).

### Announcement images (2026-11-10, started on your request "do 4+")

Queue: the 201 images named in `announcement.json` that are not local (`image/announce/*` 198, `image/item/event/*` 3; the two `.png` names were left out, see below). Plain anonymous `GET`, one at a time, 3 s apart, stop on anything other than 200, 403 or 404. **First batch of 5: all HTTP 200** (426 KB, `announce_event_1660.webp` and `_navi_01` to `_04`), saved under `work/fetched/web/image/announce/`. **The remaining 196 were not fetched:** the Claude Code permission check blocked the background run because it was not sure the short request covered server contact. Waiting for your explicit OK. The queue is easy to rebuild: every `image/...` path in `json/announcement/announcement.json` that is in none of `work/fetched/web`, `work/cache-web/web` and `work/webapp/app/web`.

### The `.png` references are not needed

38 `.png` references (39 before the announcement page was counted) are in three underscore partial stylesheets: `css/deck/_QuestDetailPopup.css`, `css/event/storyEvent/_EventClearAnimation.css` and `css/common/_wideDisplay.css`. Checked offline, no requests. None of the three is in the client's web cache (the cache holds no underscore partial), and no JS module, template or `index.html` loads them. The built screen stylesheets use the `.webp` versions of the same images (for example `pnl_rank_base.webp` in about 18 files, the `_wideDisplay` MyPage rules also in `common.css`). 35 of them have a local `.webp` twin. The rest (`common/detail/pnl_quest_award`, `user/MyPage/baloon_name_wide`, `baloon_serif_wide`) appear only in the same partials. Not fetched. Limit: a stylesheet name built at runtime cannot be ruled out, but no such code was found.

### Images that answered 403 (21, files do not exist on the server)

All `.webp` under `web/image/`, 111-byte `AccessDenied` body. Full list: `work/offline/image_403.txt`. `arena/result/animation/text_skipclear(_JP)`, `common/btn/btn_darkPurple_m`, `common/btn/btn_yellow_l`, `common/detail/ttl_kmf_detail_JP`, `common/detail/ttl_pilot_detail_JP`, `common/number/trustup_text_number{0,6,7,8,9}_large`, `compose/dummy/item_XXX_Medal2`, `compose/pnl_awakened_1`, `compose/animation/trust_text_JP`, `gacha/temp/item_XXX_ticket`, `item/main/item_XXX_GeassChess`, `item/main/item_exp_ppp`, `quest/common/dummy/capture_101101`, `quest/result/animation/dummy/chara_img`, `quest/top/another/btn_another_0101`, `user/ChangeBackground/temp/kmf_XXXXXX_home`. Placeholder names (`XXX`, `dummy`, `temp`) are probably unused template names. `trust_text_JP` and `item_XXX_ticket` were found as cached error bodies in the web cache copies, not by a request.

### Re-fetch of the images lost with the web cache (2026-11-09, with your OK)

After the web cache was cleared by mistake (see [Backup and private data](91-backup-and-privacy.md)), 988 of the 1,652 cached images were recovered from the raw cache copies. The other **661 were fetched again**, first a batch of 25, then the rest. **661 of 661 returned HTTP 200** (26.5 MB), no 403, 429 or 5xx. All 1,191 images in `work/fetched/web/image/` have valid WebP, GIF or PNG headers. When comparing lists made by Windows Python, strip the carriage return (CR) first, or every comparison fails.

## How the cache was filled, one screen at a time (history, 2026-11-08)

This is how the web app files got into the cache before they could be fetched. It is kept as a record. The rounds are finished.

### Cache re-read after you opened more screens


The game was closed and the cache was last written at 18:03. A fresh extract (`work/webapp`, the old copy was replaced) holds **12 new files**: the KMF development screen (`kmf/KmfDevelopment` and three `view/kmf/*` parts, template, CSS) and the background change screen (`user/ChangeBackground`, two views, template, CSS). Nothing from before was lost. Pages with cached API responses went from 24 to 26 (`KmfDevelopment`, `ChangeBackground`). The master lists are unchanged except `charaBirthdayLoginBonusList` (700 to 814 bytes). Endpoints with a visible caller went from 107 to 113.

**Still missing, in-game screens reachable by opening them** (JS): `arena/ArenaResult`, `guild/GuildSearch|GuildFounding|GuildApplyList`, `event/raid/*`, `event/multiFront/*`, `event/highStrategic/*`, `user/BirthdayTop`. Not reachable by normal play: `tutorial/*`, `top/Ban|Maintenance|NewVersionRecommend`.


### Round log: one screen at a time

Method: you open a screen, close the game, I extract the cache to a temporary folder, diff it against `work/webapp` and make it the new baseline. Counts exclude test files, so earlier template and CSS denominators (162, 91) were too high.

| Round | Screen you opened | New files | New page responses and master lists |
|---|---|---|---|
| 0 | Earlier sessions | KMF development, background change (12 files) | `KmfDevelopment`, `ChangeBackground` |
| 1 | Quest screen | JS: `quest/AnotherQuestTop`, `quest/RootEntangleTop`, `challenge/ChallengeTop`, 5 views. 5 templates, 3 CSS (**19 files**) | Pages `AnotherQuestTop`, `ChallengeQuestTop`, `RootEntangleTop`. 7 new master lists: `anotherQuestList`, `anotherQuestDescriptionList`, `challengeQuestList`, `challengeQuestDescriptionList`, `challengeQuestDetailList` (234 KB), `challengeQuestDetailSummaryList`, `entangleChallengeQuestList` (168 KB) |
| 2 | Costume, KMF dismantle, KMF coloring, carrying (you opened several in one round) | JS: `costume/CostumeTop`, `kmf/KmfDismantle`, `coloring/KmfColoring`, `carrying/CarryingTop`, `quest/SideQuestTop` and 4 views. 5 templates (plus `ColoringResultTemp`), 5 CSS (**21 files**) | Pages `CostumeTop`, `KmfDismantle`, `KmfColoring`, `CarryingTop`, `SideQuestTop`. 1 new master list: `sideChallengeQuestList` (23 KB) |
| 3 | Item list | JS: `user/ItemTop` and 3 views (core, item, rocket lists). Template, CSS (**6 files**) | New master list `displayGroupList` (551 bytes). Page response `ItemTop` |
| 4 | BGM setting, help, game config | JS: `user/BgmSetting`, `user/Help`, `user/HelpArrays`. 2 templates, 2 CSS (**7 files**). `GameConfig` was already cached | Pages `BgmSetting`, `Help`. No new master list |
| 5 | Profile, archive (emblem list loaded with it) | JS: `profile/MyProfile`, `user/EmblemTop`, `user/ArchiveTop`, `PilotArchive`, `KmfArchive`, `QuestArchive`, `OtherStoryArchive` and 1 view. 9 templates, 7 CSS (**23 files**) | Pages `MyProfileTop`, `ArchiveTop`, `EmblemTop`, `PilotArchive`, `KmfArchive`, `QuestArchive`, `OtherStoryArchive`. New master lists: `otherArchiveList`, `otherArchiveGroupList`, `endEventList`, `displayEmblemList`. **Dropped as account data:** `closedUserQuestList`, `closedUserExpeditionAreaList` (see below) |
| 6 | Arena, guild | JS: `arena/ArenaTop`, `arena/ArenaDeck`, `guild/GuildSkillTop`. 3 templates, 3 CSS (**9 files**) | Pages `ArenaTop`, `ArenaDeck`, `GuildSkillTop`. New master lists: `arenaLeagueRankList`, `arenaDefenseTotalRewardList`, `affectorCodeGroupList` |
| 7 | Enemy detail | JS `detail/EnemyDetail`, template `EnemyDetailPopup` (**2 files**) | None |

Privacy note (round 5): the extractor's filter missed two lists whose names start with `closedUser` (quest rank and clear times of your account). They were never written to `work/webapp`. `scripts/webcache_extract.py` now drops the prefix, and the baseline was re-extracted. A scan of the other lists' first 20 KB for account-like field names found nothing.

Observations from round 1: one hub screen loads several sub-pages at once (side quest, other quest, entangle, challenge), so a single visit can fill several gaps. `SideQuestTop` is still missing. Master lists now: 38 (was 31). Endpoints with a visible caller: 114. Pages with cached responses: 29. Only page titles were checked, no account data was read.


### Screen checklist (status 2026-11-08, after round 3, superseded)

This list was used to decide which screens to open in the game. It is superseded: the missing files were fetched on 2026-11-09, so no screen has to be opened for the files any more. Only a page response (account data, private) would still need the screen.

| Done | Screen (how to reach it) | Fills gaps for |
|---|---|---|
| [x] | KMF development | `kmf/KmfDevelopment` |
| [x] | Background change | `user/ChangeBackground` |
| [x] | Quest screen (also loads other quest, challenge, entangle) | `quest/AnotherQuestTop`, `quest/RootEntangleTop`, `challenge/ChallengeTop` |
| [ ] | Multi-front event (button on the quest screen, only while an event runs) | `event/multiFront/*` |
| [ ] | Story event (button on the quest screen, only while an event runs) | event story pages |
| [x] | Item list (global menu, `itemBtn`) | `user/ItemTop` |
| [x] | Emblem list, profile (global menu, `profileBtn`) | `user/EmblemTop`, `profile/MyProfileTop` |
| [x] | Costume | `costume/CostumeTop` |
| [~] | Guild: skills done. Search, founding, apply list open (probably only reachable without a guild, or for the guild leader) | `guild/GuildSearch`, `GuildFounding`, `GuildApplyList`, `GuildSkillTop` |
| [~] | Arena: top and deck done. Result screen (`arena/ArenaResult`) needs an arena battle | `arena/*` |
| [x] | KMF dismantle, coloring, carrying | `kmf/KmfDismantle`, `coloring/KmfColoring`, `carrying/CarryingTop` |
| [x] | Enemy detail (from a quest or battle preview) | `detail/EnemyDetail` |
| [x] | BGM setting, help (birthday still open) | `user/BgmSetting`, `user/BirthdayTop`, `user/Help` |
| [x] | Archives: pilot, KMF, quest, other story | `user/ArchiveTop`, `PilotArchive`, `KmfArchive`, `QuestArchive`, `OtherStoryArchive` |
| [ ] | Raid and high strategic events (only if an event is running) | `event/raid/*`, `event/highStrategic/*` |
| [x] | Side quest (button in the quest screen's "other quests" overlay) | `quest/SideQuestTop`. Needs an active `SIDE` campaign. Last `SIDE_QUEST` banner ended 2024-06-27 (inferred from the cached banner list), so it is probably locked now. The code and a page response are cached anyway (round 2) |


### Image coverage before the fetches (2026-11-08, superseded)

Method: a read-only listing of the cache index (URL paths only, no query strings, nothing written to `work/`) against every `image/...` string in the cached JS, templates, CSS and JSON. Script is in the session scratchpad only.

- **1,649 `.webp` and 3 `.gif` files are in the cache**, all under `/web/image/` (`common` 463, `user` 255, `quest` 209, `item` 155, `compose` 79, `navi` 79, `expedition` 51, `gacha` 49 and more). No cached image has zero size.
- **Static references** (a full file name in the code): 1,426. **1,024 (72%) are cached, 402 are missing.** The missing ones are spread over screens you did open, so they are states or variants you did not trigger: `user/Archive` 24, `arena/top` 20, `user/AnnouncePopup` 19, `common/detail` 18, `arena/entry` 16, `quest/result` 16, `common/number` 12, `user/LoginBonus` 12. 83 of them have a state suffix (`_active`, `_off`, `_lock`, `_push` and so on), 63 are `_JP` text images.
- **Dynamic references** (name built at runtime, 66 prefixes): they depend on master data, so the missing share can only be estimated from the prefix. 12 prefixes have **no cached file at all**: `image/event/raid/`, `image/event/challenge/`, `image/loginbonus/logo_`, `.../lotteryresult_`, `image/quest/top/campaign/btn_side_campaign_`, `.../btn_entangle_campaign_`, `image/tutorial/navicharacter_` and others. These belong to events, campaigns, the tutorial and login bonuses. Others have only 1 to 3 cached files (`image/item/event/item_`, `icon_weapon_`, `icon_kmf_`).
- **Images for the 84 missing web files** (event, guild search, tutorial, error screens) are not counted: their files are not in the cache, so their image references are unknown.
- Not checked: whether Unity loads any of these from bundles instead, and how many files the full set holds. The real server's total is unknown.

**Consequence at that time:** an offline game would have shown broken images for variants and for event, campaign and tutorial art. **Superseded:** the images were recovered and fetched, see the current state above.
