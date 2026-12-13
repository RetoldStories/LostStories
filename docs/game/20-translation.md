# Translation

This page collects everything about translating the game: the plan and the decisions so far, where all the text is and how much there is, the story text and how a translation gets into the game, the menu text, text baked into images, and the fonts.

**Status: on hold (your decision).** Nothing for the translation is installed and nothing has been tried in the game. Everything below comes from reading local files.

## The plan

The decisions so far (2026-11-08 and 2026-11-12):

- **A human translator** writes the translation. No machine translation, no online service, no AI model.
- **Everything stays offline and local**, and the text is loaded into the game.
- **The loader is BepInEx with a plugin of our own** (decided 2026-11-12). The plugin swaps the story JSON in memory, so game files stay original. Replacing the JSON in the cached bundles was considered and rejected ([see below](#two-routes-into-the-game-2026-11-12)). BepInEx already runs in the test VM; installing it in this PC's game folder needs your OK.
- The tooling serves the translator: export the source text, import the translation, load it into the game. The file formats are not decided.
- The English (global) version and its datamine are **not used** as a source (your decision, 2026-11-09). At most they serve as a visual reference for redrawn images.

## Where the text is

The game's text sits in six places, each needing its own way in. The routes are all untested.

- **The story:** JSON in bundles (`Json/Adv`, `Json/Live2dCommand`), extracted to `data/research/game/story`. 110,073 unique strings, 2.84 million characters. Our plugin swaps the text when the JSON loads ([Story text](#story-text)).
- **Battle navigation lines:** wave events (`SHOW_NAVIGATION_SERIF_WINDOW`) inside the battle start data. Only the two prologue battles are local (8 lines); for all others the server sends them. The same plugin can hook the battle start JSON. The game splits the lines of one field at ASCII `,`, so translations must avoid that character there ([Battle start format](../../server/docs/35-battle-start-format.md)).
- **Caption lines in story movies:** Timeline `CaptionClip` objects in 160 `captionmovies` bundles, 396 lines (364 unique). They are **not in the story JSON** (checked 2026-11-10), so they need their own export and loader.
- **Menus and game data:** the web app in the embedded Chromium, with its data from the server (`/api/page/*`). About 10,300 unique strings, 546,000 characters. They can be translated at display time in the web view, or simply served translated by our own server ([Menus and game data](#menus-and-game-data)).
- **Unity UI strings:** C# string constants, mostly in `Zero.Constants.Language`, about 150 to 180 visible strings (an estimate). Reachable with XUnity or a patch.
- **Text in images:** about 620 web images and about 120 to 130 Unity textures. They have to be redrawn ([Text baked into images](#text-baked-into-images)).

**XUnity cannot reach the menus**, because they are a web page, not Unity UI.

## Story text

### Volume

Measured from all 11,404 story JSON bundles; the table of every line is `data/research/game/story/lines.tsv` (`cgls translation export`). There are 216,033 strings with Japanese, of which **110,073 are unique (2,840,786 characters)**. Among them:

- 94,943 dialogue lines (`serif`), 52,339 of them voiced;
- 84,530 uses of speaker names, 2,316 different ones;
- 4,207 place captions;
- 32,077 character voice lines (`Json/Live2dCommand`).

The biggest groups are the main story (91,998 strings), story events (50,125), character voice lines (32,077), Akito (12,963), Entangle (8,792), bonds (7,744) and other stories (5,810). The JSON holds no English; the only hint of a multi-language design is the field `place.jp`.

### Format of a line

```json
{"serif":{"text":"今日も用事があって……","id":40,"speaker":{"text":"[HERO_NAME]"},"size":"m","voiceId":"cue_1"}}
```

A line can contain four kinds of markers, which a translation has to keep:

- `%僕%私%` gives male and female wording (`%male%female%`), chosen at display time (3,307 strings).
- `[HERO_NAME]` is the player's name (761 strings).
- `[base:reading]` is ruby, a reading aid such as `[武士:もののふ]` (137 strings).
- `<color="white">...</color>` is TextMeshPro rich text (68 strings).

Each story has an entry file that lists its `command`, `voice` and `transform` files; the loader is `GameEngine.Addresses/Adv.cs`.

For example, `StoryEvent_1370_01_1_0` (event 1740, episode 1) is a 303-byte header that lists the command files, plus `StoryEvent_1370_01_1_0_command.json` (44 KB, 7 groups, 563 commands, 81 of them `serif`). The translatable fields are `serif.text`, `serif.speaker.text` and `place.jp`. Each `serif` has an `id` (20, 30, 50, ...) which, together with the story id, is a stable key for the translation file. Story episodes are started by id from the quest data (`startStoryNo`, for example `StoryEvent_1370_01_1_0`); all 935 ids that local quests name exist in the story bundles ([Events, quests and battle data](../server/34-events-and-quests.md)).

Rules that follow from the format:

- Keep `[HERO_NAME]`. Keep both sides of `%male%female%` balanced, even when they are the same in English.
- Ruby is rare and can be dropped. An English line must not contain `[`, `:` and `]` in that order.
- Speaker names (2,316) and places suit a glossary.

### How a translation should get in

The text should be swapped **in the JSON before the game parses it**. Then the game still handles the markers, the typewriter effect, the voices and the player's name itself. A display-time hook such as XUnity would see lines in pieces and with the name already inserted (*inferred*). The candidate hooks are `GameEngine.Adv/AdvStartUpAsset.cs` and `Zero.Live2d/Live2dCommandJsonProvider.cs`. The bundles on disk stay unchanged.

The planned plugin is C#, built like our first one ([BepInEx and our plugins](../tooling/53-bepinex.md)), using Harmony. Besides the story JSON, it can hook the battle start JSON for the navigation lines and the Timeline `CaptionClip` for the movie captions. It reads a local translation file keyed by story id and line id, and can reload it while the game runs.

### Two routes into the game (2026-11-12)

**Route B was chosen on 2026-11-12:** a BepInEx plugin of our own. Route A stays documented as a fallback, for example for a quick check whether a line fits. Both use the same export, translation file and import.

| | A: replace the JSON in the cached bundles | B: BepInEx plus our own plugin |
|---|---|---|
| How | Copy the bundle to `data/`, swap the text with UnityPy, write it back under the same file name in `LocalLow\Unity\dmm_ロススト` | Swap the JSON in memory before the game parses it (hooks above) |
| Code in the game | None | Loader and plugin |
| Game files | **Changed** (needs your OK; the backup covers them) | Unchanged |
| Game updates a story, or the game clears its cache (`Caching.ClearCache`) | That story is Japanese again until patched again | Not affected |
| Undo | Put the originals back | Remove the plugin |
| New events | Patch again after each download | Translated as soon as the file has the lines |
| Translator workflow | Repack, write, restart for every change | Reload the translation file while the game runs |
| Text outside the story JSON (code strings, movie captions) | Code strings not reachable | Reachable from the same plugin |
| Risks | Changes game data | Loader in the game folder; a game update can break hooks |

**Why route A should work** (verified from the catalog and the code, untested in the game): all 11,404 story bundles have `m_Crc: 0` and `m_UseCrcForCachedBundles: false` in `Json_catalog.json`, and `Zero.Common/ResourceManager.cs` uses Unity's normal cache without any MD5, SHA or CRC check of cached files. A first test, once you agree: patch line 20 of `StoryEvent_1370_01_1_0` and open it in the game.

## Caption lines in movies

`cgls translation timeline` extracts the caption lines to `data/research/tables/timeline_captions.tsv`, with speaker, text and voice cue sheet (checked 2026-11-10). `cgls translation caption-match` compared them with all story lines: only short exclamations and stock phrases such as `イエス、ユアマジェスティ！` match, and those match other stories. So the captions need their own translation. The 105 caption movie bundles without captions hold no text.

## Menus and game data

The menus get their text from the server's master data ([how the web app works](../server/36-web-app.md)). Measured from 31 lists on 2026-11-06: **10,348 unique strings with 545,665 characters.** The app's own JavaScript and HTML add about 1,500 strings (28,000 characters, legal text included).

Most of it is enemies: `npcList` alone has 10,292 entries with 4,668 unique strings and 336,126 characters, but it repeats a lot (one description is used 224 times), so the real work is smaller. Then come `cardList` (pilots and skills: 2,681 strings, 94,392 characters), `knightmareFrameCustomizeList` (1,094 strings, 39,654 characters), `knightmareFrameList` (546 strings, 26,450 characters), `charaList` (677 strings, 15,409 characters) and `itemList` (651 strings, 14,423 characters). Everything else (`gimmickList`, `emblemList`, `backgroundGroupList`, `shopList`, `costumeList`, ...) adds about 35,000 characters.

**Official English names** exist for all 203 characters (`charaList.enFullName`), for 216 of 238 KMF (`knightmareFrameList.enName`) and for enemies (`npcList.enFullName`), which makes a good start for a glossary. `cardList.enName` is useless (always `Non`), and items, skills and descriptions have no English at all.

**Markers to keep:** `%s11` and `%s21` (numbers filled in at display, 1,051 strings), `@` (probably a line break, 100 strings), `\r\n` (3,783 strings) and `[HERO_NAME]` (3 strings).

Notes for translating the menus:

- **Translate for display only.** There is nothing on disk to patch. With our own server, the master data can simply be served translated.
- A table keyed by the Japanese text works across repeated strings. An id-based table is safer where one Japanese string needs two different translations.
- **Risks with the real server** (untested): the app reports script errors to `/system/logger`, battle data can be logged to the server, and some actions send text back (`gameUser/set/name`). Translated text must never reach a request.

## Strings in the code

`cgls game strings` found 429 Japanese literals in `data/research/game/src`. Many are logs, debug options or editor labels. The ones a player sees:

- **`Zero.Constants.Language`** (75 strings): download dialogs, skill and trap hints, the labels `敵` and `味方`. They contain placeholders such as `{level}` and colour tags that must stay.
- **Battle UI popups** (23): `リトライ`, `バトルをリタイアします。`, `メニュー`.
- **The prologue** (20): default hero names (`マリオ`, `マーヤ`), name input errors, quality labels.
- **Story UI** (10): skip popups and the chapter format `{n}章`. The code checks for the word `章` in chapter numbers, so changing it needs care (*inferred*).
- **Others** (about 25): speed labels, daily quest names, network errors such as `通信エラー`.

## Text baked into images

Images with Japanese text cannot be translated by changing a string; they must be redrawn. The counts below are estimates: they were made by eye on contact sheets, without text recognition (2026-11-10).

**In short:** of 2,177 web images (the menus), **about 620** carry Japanese text (28 %, somewhere between 550 and 690). Of the Unity textures (battle UI, gacha banners, loading screens, the game folder), **about 120 to 130** do. About 410 more web images carry only Latin text or digits (`BATTLE CLEAR`, `1st`, rank letters), which need no translation into English.

### Web images

`cgls translation image-sheets` grouped the images by file name, and 510 of them were viewed (the sheets were in the scratch folder, private, and deleted with it on 2026-12-07; the command now writes to `data/research/image-review/`). The estimates by group:

- Names ending in `_JP`: 250 of 265, mostly big words like `ストーリークリア`, tab headers and mode banners.
- Names without a keyword: 303 of 686, including 79 help panels in `navi/`, 75 emblem plates, 36 chat stickers and event art.
- Banners and logos: 25 of 61 (gacha banners, event headers).
- `ttl_` or `title` images: 13 of 38.
- Buttons: 13 of 188; most button labels are real HTML text.
- Backgrounds and frames: 16 of 495 (very uncertain; only 30 were viewed).
- `text_` images, numbers and icons: none of 444 (digits and English words).

There is **no language switch for images**: the `_JP` names are written directly into the CSS and templates, so a replacement has to keep the path. With our own server, a translated image can simply be served under the same path (*inferred*). New events bring new images, so this is an ongoing cost.

### Unity textures

`cgls translation textures` drew sheets of the textures in the bundle cache and the game folder, plus a list of all 4,500 sprite names in the UI groups (output in `data/research/game/bundle-textures/`). With Japanese text:

- **42 of the 43 `_JP` sprites** in the battle UI atlases: hexagon buttons and labels such as `キャンセル`, `出撃`, `撤退`, `発動中`, `装備中`.
- **About 37 of 57 gacha banners** (`gachatop/scout_img_*`), for example `★4 パイロット確定` and `ピックアップ`.
- **All 17 loading screens:** a place name and a paragraph of lore.
- **About 12 of 155 images in the game folder** (`.assets` files): four prologue lines (`選択肢はふたつしかない──`), the titles `プレイヤー名入力` and `プレイヤー選択`, and about six game logos.
- **A few small labels** in the 188 battle UI prefabs (`侵入`, `撃退`, `パイロット`), probably copies of atlas sprites.

The 374 quest map name plates (`loc_*_name`) are **already English** (`Shinjuku Ghetto`, `Tokyo Settlement`). Icons, traps, props, stills, backgrounds, pilots and the raw image bundles (about 32,000, sampled) showed no text.

These textures sit inside bundles or the game folder, so they cannot be swapped by serving a file. A replacement needs XUnity's texture swap or rebuilt bundles (both untested). The art groups were only sampled, and small text on the battle header bars was hard to read at thumbnail size.

**Next step:** decide the image workflow with the translator: who redraws, in which format, and how the images get in (our server for web images, XUnity for textures).

## Fonts

The two TextMeshPro fonts, `FOT-UDKakugoC80Pro-M SDF` for story text and `FOT-TsukuAOldMinPr6-B SDF` for chapter titles, contain all basic Latin letters, digits and punctuation, so English needs no new font. Accented letters were not tested. Whether translated lines fit the text boxes is unknown.

## Open questions

1. Does the game start with BepInEx installed?
2. Do the JSON and web view hooks work?
3. Would the server react to a modded client?
4. Do translated lines fit?
5. Is there text burned into the videos? (Low priority: it needs the videos decoded, which is otherwise not needed.)
