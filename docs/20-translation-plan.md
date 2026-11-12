# Translation plan

Updated 2026-11-10. Audience: you and Claude. Related: [Story text](21-story-text.md), [Menus and master data](22-menus-and-master-data.md), [Loading into the game](23-loading-into-the-game.md), [Text baked into images](24-text-in-images.md).

**Status: on hold (your decision).** Nothing is installed and nothing has been tried in the game. All findings come from reading local files.

## Decision (2026-11-08)

- **A human translator** writes the translation. No machine translation, no online service, no AI model.
- **Everything stays offline and local**, and the text is loaded into the game.
- **Loader: BepInEx with a plugin of our own (decided 2026-11-12).** The plugin swaps the story JSON in memory; game files stay original. Installing BepInEx needs your OK. Replacing the JSON in the cached bundles was considered and rejected ([Story text](21-story-text.md#two-routes-into-the-game-2026-11-12)).
- The tooling serves the translator: export the source text, import the translation, load it in the game. Formats are not decided.
- The English (global) version and its datamine are **not used** as a source (your decision, 2026-11-09). At most they serve as a visual reference for redrawn images.

## Where the text is

| Text | Where it lives | Amount | Likely route (untested) |
|---|---|---|---|
| **Story** | JSON in bundles (`Json/Adv`, `Json/Live2dCommand`), extracted to `work/story` | 110,073 unique strings, 2.84 M characters | A plugin swaps the text when the JSON loads ([Story text](21-story-text.md)) |
| **Battle navigation lines** | Wave events (`SHOW_NAVIGATION_SERIF_WINDOW`) inside battle start data: local only for the two prologue battles, otherwise sent by the server | Prologue: 8 lines | Same plugin, hooking the battle start JSON. Lines in one field are split at ASCII `,`, so translations must avoid `,` there ([Battle start format](35-battle-start-format.md)) |
| **Caption lines** in story movies | Timeline `CaptionClip` objects in 160 `captionmovies` bundles | 396 lines, 364 unique | Own export and loader. **Not in the story JSON** (checked 2026-11-10) |
| **Menus and game data** | Web app in an embedded Chromium. Data from the server (`/api/page/*`) | About 10,300 unique strings, 546,000 characters | Translate at display time in the web view, or in our own server's data ([Menus and master data](22-menus-and-master-data.md)) |
| **Unity UI strings** | C# string constants, mostly `Zero.Constants.Language` | About 150 to 180 visible strings (estimate) | XUnity or a DLL patch |
| **Text in images** | Web images and Unity textures | About 620 web images, about 120 to 130 Unity textures | Redraw. Serve web images from our server, swap textures through XUnity ([Text baked into images](24-text-in-images.md)) |

**XUnity cannot reach the menus**, because they are a web page, not Unity UI.

## Caption lines (checked 2026-11-10)

- `scripts/timeline_survey.py` extracts them to `work/offline/timeline_captions.tsv` (speaker, text, voice cue sheet).
- `scripts/caption_story_match.py` compared them with all story lines: only short exclamations and stock phrases (`イエス、ユアマジェスティ！`) match, and those match other stories. So they need their own translation.
- The 105 caption movie bundles without captions hold no text.

## Strings in the code

`scripts/code_japanese_strings.py` found 429 Japanese literals in `work/src`. Many are logs, debug options or editor labels. The visible ones:

| Where | Strings | Examples |
|---|---|---|
| `Zero.Constants.Language` | 75 | Download dialogs, skill and trap hints, labels `敵` `味方`. Contains placeholders such as `{level}` and colour tags that must stay |
| Battle UI popups | 23 | `リトライ`, `バトルをリタイアします。`, `メニュー` |
| `Prologue` | 20 | Default hero names (`マリオ`, `マーヤ`), name input errors, quality labels |
| Story UI | 10 | Skip popups, chapter format `{n}章` |
| Other (speed labels, daily quest names, network and DMM errors) | about 25 | `通信エラー`, `DMM GAMES PLAYERから起動して下さい。` |

The code checks for the word `章` in chapter numbers, so changing that word needs care (*inferred*).

## Fonts

The two TextMeshPro fonts (`FOT-UDKakugoC80Pro-M SDF` for story text, `FOT-TsukuAOldMinPr6-B SDF` for chapter titles) contain all basic Latin letters, digits and punctuation, so English needs no new font. Accented letters were not tested. Whether translated lines fit the text boxes is unknown.

## Open questions

1. Does the game start through DMM with BepInEx installed?
2. Do the JSON and web view hooks work?
3. Would the server or DMM react to a modded client?
4. Do translated lines fit?
5. Is there text burned into the videos? (Low priority: needs the videos decoded, which is otherwise not needed.)
