# Translating the game: plan

Date: 2026-11-06, updated 2026-11-08. Audience: you and Claude. Related: [Progress](00-progress.md), [Story text](21-story-text.md), [Menus and master data](22-menus-and-master-data.md), [Unity UI and fonts](23-unity-ui-and-fonts.md), [XUnity setup and claim check](24-xunity-setup.md).

All findings come from read-only analysis. **BepInEx and XUnity are not installed, and no translation has been tried in the game.** The source writeup is `C:\Users\<user>\Desktop\codegeass-translation-chat.md` (2026-10-12, left in place).\n
## Result first

The game has three separate text systems, and each needs a different approach:

| Text | Where it lives | Status | Likely approach (all untested) |
|---|---|---|---|
| **Story** | JSON in Addressables bundles (`Json/Adv`, `Json/Live2dCommand`) | **Extracted, verified** | Plugin swaps JSON text as it loads |
| **Menus and game data** (home, quests, decks, gacha, shop, card and item names) | Web app in embedded Chromium, data from `/api/page/*` | **Verified from cache**, about 546,000 characters so far | Plugin injects a translation script into the web view |
| **Battle and other Unity UI** | C# strings (about 150 to 180 player-visible ones, 75 of them in `Zero.Constants.Language`), prefabs, some data assets, and **396 Timeline caption lines** in 160 caption movie bundles | Mapped 2026-11-09, see [Battle UI, Timeline and text in the code](54-battle-ui-timeline-and-code-strings.md) | XUnity.AutoTranslator |
| Text baked into images and video | Web images and Unity sprites, for example `loc_104191_name` | Web images surveyed: about 620 of 2,177 carry Japanese text, see [Text baked into images](25-text-in-images.md). Unity textures and video not surveyed | Replace files (served by our server) or texture replacement, likely last |

**Correction:** on 2026-11-06 this page first called XUnity a good fit for "menus". That was wrong: **XUnity cannot reach most menus**, because they are not Unity UI.

## Decision (2026-11-08): human translation, offline, local, in the game

Your decision: **translations are written by a human translator. Everything is offline and local, and the translated text goes directly into the game.** No online service, no cloud machine translation and no model in the loop.

What follows from it:

- **The game files must change.** The text has to reach the game through a loader that reads local translation files, for example BepInEx with a plugin. That is a change to the game folder and needs your explicit OK before anything is installed or started.
- **Tooling is about the translator's workflow:** export the source text in a form a translator can work with, import the finished translation back, and load it in the game. Formats and layout are not decided yet.
- **Machine-translation options are dropped.** The earlier comparison (online services through XUnity with their request limits and privacy cost, a local model, an offline machine batch) is no longer relevant. XUnity's built-in translators are not used.
- **The glossary** (official English names from the master data, speaker and place names from `lines.tsv`) stays useful as a reference for the human translator, but it is not started.
- **Translation work is on hold.** You asked to leave it aside for now. It stays a separate section of these docs (Translation in the table of contents).

## Open questions

1. Does the game start normally with BepInEx through DMM? Needs a test that changes the game folder.
2. Do the planned JSON and web view hooks work in practice? Needs a plugin and a live test.
3. Would the server or DMM react to a modded client? Native code and server side are unknown.
4. How much text is baked into images? **Answered for the web images** (about 28 %, see [Text baked into images](25-text-in-images.md)). Unity textures and video are not surveyed.
5. Do translated lines fit the text boxes?
