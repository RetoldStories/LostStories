# Menus and master data (web app)

Date: 2026-11-06, updated 2026-11-09. Audience: you and Claude. Related: [Translation plan](20-translation-plan.md), [Backup and privacy](91-backup-and-privacy.md). **`work/webapp/` is private.**

## Menus are a web app (verified 2026-11-06)

`Zero.Web/VuplexWebView.cs` loads `https://app.lost-stories.net/web/index.html`. The cache in `Vuplex.WebView\chromium-cache\Cache` shows:

| Part | Content |
|---|---|
| `/web/js`, `/web/template`, `/web/css` | App code on Backbone, Underscore, jQuery and RequireJS. Fixed UI strings sit here, for example `お気に入り`, `編成リセット`, `スタミナが全回復しました。` |
| `/api/page/<Page>` | Server JSON for 24 cached pages: `MyPage`, `QuestTop`, `MainStoryTop`, `DeckFormation`, `GachaTop`, `ShopTop`, `GuildTop`, `ComposePilot`, and others |
| Lists in those responses | `cardList` (689), `itemList` (452), `charaList` (203), `knightmareFrameList` (238), `costumeList` (550), `npcList` (10,292), `gimmickList`, `locationList`, `challengeGroupList`. Single responses reach 12.7 MB |
| `/web/json` | `announcement_digest.json`, `event_banner.json` |

**So this is the answer to "where is master data": it comes from the server through the API, inside page responses.** See the next section.

**Possible route (untested):** Vuplex exposes `PageLoadScripts` and `ExecuteJavaScript` (`Vuplex.WebView/IWebView.cs`). A plugin could add a script that translates the page, or the response data for display only. Requests to the server must stay unchanged. Whether the server or DMM would notice is unknown.

## Master data in detail (verified 2026-11-06)

"Master data" here means the game's fixed definitions: cards, characters, machines, items, enemies and shops. There is no master data file on disk. The server sends it inside page responses, for example `/api/page/MyPage`, mixed with the player's own data. The only local copy is the web cache, extracted to `work/webapp/master/` by `scripts/webcache_extract.py`.

**The data flow:**

1. Unity opens the web app (`Zero.Web/VuplexWebView.cs`).
2. The web app's `ajaxControl.js` requests `/api/page/<Page>` with session headers such as `F4-Access-Token`.
3. Page code picks the lists it needs and fills its HTML templates.
4. For battle, the web app passes JSON to Unity as a string (`Zero.Web.Command.Scene/PushBattleBase.cs`). So names such as `PilotStatusData.charaName` reach Unity from the server too.

**Size of the text.** From the 31 saved lists: **10,348 unique strings, 545,665 characters**. Fixed strings in the web app's JS and HTML add about 1,468 strings and 27,790 characters (a rough pattern match, and it includes legal text such as purchase terms).

| List | Entries | Unique strings | Characters | Text fields |
|---|---|---|---|---|
| `npcList` (enemies) | 10,292 | 4,668 | 336,126 | `description`, `name`, `fullName` |
| `cardList` (pilot cards, with skills) | 689 | 2,681 | 94,392 | `name`, `description`, skill `name` and `description` |
| `knightmareFrameCustomizeList` | 305 | 1,094 | 39,654 | `description`, `name` |
| `knightmareFrameList` | 238 | 546 | 26,450 | `name`, `description`, `generation` |
| `charaList` | 203 | 677 | 15,409 | `fullName`, `shortName`, `description`, `profile` |
| `itemList` | 452 | 651 | 14,423 | `name`, `shortDescription`, `description` |
| `gimmickList` | 446 | 242 | 9,555 | `name`, `description` |
| `emblemList` | 544 | 542 | 7,630 | `name` |
| `backgroundGroupList` | 52 | 103 | 7,162 | `name`, `description` |
| `shopList` | 12 | 440 | 7,042 | `name`, `description` |
| `costumeList` | 550 | 482 | 4,191 | `name` |

**Official English names exist for some entries.** They are useful for a glossary:

| Field | Coverage | Example |
|---|---|---|
| `charaList.enFullName`, `enShortName` | 203 of 203, 126 unique | `ルルーシュ・ランペルージ` = `Lelouch Lamperouge` |
| `knightmareFrameList.enName` | 216 of 238, 179 unique | `ランスロット・コンクエスター` = `Lancelot Conquista` |
| `npcList.enFullName` | All, 77 unique | `サザーランド` = `Sutherland` |
| `cardList.enName` | **Useless**: all 689 are `Non` | |

Item names, skill names and all descriptions have no English field. These names were not checked for spelling against official English material.

**Markers to keep when translating:**

| Marker | Meaning | Strings | Example |
|---|---|---|---|
| `%s11`, `%s21` | Number filled in at display, often followed by a literal `%` | 1,051 | `再配置時間を%s11%短縮する` |
| `@` | Probably a line break (inference from where it sits in the text) | 100 | `特別派遣嚮導技術部で開発された@第七世代ＫＭＦ` |
| `\r\n` | Line break | 3,783 | |
| `[HERO_NAME]` | Player's name | 3 | `[HERO_NAME]・ディゼル` |

**Limits of this data:**

- **It is a snapshot** of what this account opened and the cache kept: 24 page types and 31 lists when this page was written (2026-11-06), 47 page types and 47 lists on 2026-11-09 after more screens were opened (see [Web files and fetch log](46-web-files-and-fetch-log.md)). Screens never opened (events, guild search, tutorial) have no cached data, see [Missing files audit](14-missing-files-audit.md). New events add data.
- Whether lists are complete was not checked. They look global rather than per account, because `cardList` has 689 entries next to the 106 in the account's own `userCardList`.
- `npcList` has much repetition, such as one description used 224 times, so its true workload is smaller than its entry count suggests.

**Consequences for translation:**

- **Translate for display only, at the moment the response arrives or the page renders.** Since the server sends the data, there is nothing on disk to patch, and new content arrives in Japanese until the table is updated.
- A translation table keyed by the Japanese text would keep working across entries that share a string, and it needs no knowledge of ids. An id-based table would be safer where one Japanese string needs different English.
- A simple search of the JS found no comparison of `name` to a Japanese literal. Lookups seen use ids such as `cardId`. So changing display names is unlikely to break logic, but this is not proof.

**Risks to check before any live test (from the code, untested):**

- **The app reports errors to the server:** `apiPathMapping.js` has `jsErrorSend` at `/system/logger`. A faulty injected script could produce error reports the server can see.
- **Battle data can be logged to the server:** `PushBattleBase` sends its parameters through `Utils.SendBattleLog` when `Utils.IsLoggingUser` is set. If translated text is in that data, the server could see it. Translate names in Unity's display rather than in the data passed to it.
- **Never let translated text reach a request.** Some actions send text back, such as `gameUserSetName` and `gameUserSetComment`.

**Privacy.** Cached responses mix master data with account data. `webcache_extract.py` drops `user*`, `gameUser`, `guild*` and similar lists before saving, plus any list with member fields, and never writes query strings. On 2026-11-06 a first run wrongly saved `itemRequestList`, which holds other guild members' data. Only its field names and a character count were displayed. It was deleted and the filter was fixed, and a search of the saved lists now finds no member fields. Still treat `work/webapp/` as private until reviewed.
