# Menus and master data (web app)

Updated 2026-11-10. Audience: you and Claude. Related: [Translation plan](20-translation-plan.md), [Replacing the server](../offline-server/docs/30-replacing-the-server.md), [Backup and private data](91-backup-and-privacy.md). **`work/webapp/` is private.**

## In short

- **The menus are a web app.** Unity shows `https://app.lost-stories.net/web/index.html` in an embedded Chromium (Vuplex). The app uses Backbone, Underscore, jQuery and RequireJS.
- **Master data** (cards, characters, KMF, items, enemies, shops) **is not on disk.** The server sends it inside page responses (`/api/page/<Page>`), mixed with the player's own data.
- The local copy comes from the web cache: `work/webapp/master/` (`cgls web extract`, which drops account lists). The complete web app code is local too ([Web files and fetch log](36-web-files-and-requests.md)).

## Data flow

1. Unity opens the web app.
2. The app requests `/api/page/<Page>` and stores the lists it gets.
3. Page code fills its HTML templates from the stored lists.
4. For a battle, the app passes JSON to Unity, so names in battle also come from the server.

## Size of the text

From 31 lists (2026-11-06): **10,348 unique strings, 545,665 characters.** The app's own JS and HTML add about 1,500 strings (28,000 characters, including legal text).

| List | Entries | Unique strings | Characters |
|---|---|---|---|
| `npcList` (enemies) | 10,292 | 4,668 | 336,126 |
| `cardList` (pilots and skills) | 689 | 2,681 | 94,392 |
| `knightmareFrameCustomizeList` | 305 | 1,094 | 39,654 |
| `knightmareFrameList` | 238 | 546 | 26,450 |
| `charaList` | 203 | 677 | 15,409 |
| `itemList` | 452 | 651 | 14,423 |
| Others (`gimmickList`, `emblemList`, `backgroundGroupList`, `shopList`, `costumeList` ...) | | | about 35,000 |

`npcList` repeats a lot (one description is used 224 times), so the real work is smaller.

**Official English names** exist for characters (`charaList.enFullName`, all 203), KMF (`knightmareFrameList.enName`, 216 of 238) and enemies (`npcList.enFullName`). `cardList.enName` is useless (all `Non`). Items, skills and descriptions have no English. Good for a glossary.

**Markers to keep:** `%s11`, `%s21` (numbers filled in at display, 1,051 strings), `@` (probably a line break, 100), `\r\n` (3,783), `[HERO_NAME]` (3).

## Limits

- **A snapshot** of what this account opened: 47 page types and 47 lists (2026-11-09). Event screens never opened have no data, and new events add more.
- The lists look global, not per account (689 cards in `cardList` against 106 owned).

## Translation notes

- **Translate for display only.** There is nothing on disk to patch. With our own server, the master data can simply be served translated.
- A table keyed by the Japanese text works across repeated strings. An id-based table is safer where one Japanese string needs two translations.
- **Risks with the real server** (untested): the app reports script errors to `/system/logger`, battle data can be logged to the server, and some actions send text back (`gameUser/set/name`). Translated text must never reach a request.
