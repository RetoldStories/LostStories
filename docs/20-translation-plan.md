# Translating the game: plan

Date: 2026-11-06, updated 2026-11-08. Audience: you and Claude. Related: [Progress](00-progress.md), [Story text](21-story-text.md), [Menus and master data](22-menus-and-master-data.md), [Unity UI and fonts](23-unity-ui-and-fonts.md), [XUnity setup and claim check](24-xunity-setup.md).

All findings come from read-only analysis. **BepInEx and XUnity are not installed, and no translation has been tried in the game.** The source writeup is `C:\Users\<user>\Desktop\codegeass-translation-chat.md` (2026-10-12, left in place).\n
## Result first

The game has three separate text systems, and each needs a different approach:

| Text | Where it lives | Status | Likely approach (all untested) |
|---|---|---|---|
| **Story** | JSON in Addressables bundles (`Json/Adv`, `Json/Live2dCommand`) | **Extracted, verified** | Plugin swaps JSON text as it loads |
| **Menus and game data** (home, quests, decks, gacha, shop, card and item names) | Web app in embedded Chromium, data from `/api/page/*` | **Verified from cache**, about 546,000 characters so far | Plugin injects a translation script into the web view |
| **Battle and other Unity UI** | C# strings, prefabs, some data assets | Partly mapped | XUnity.AutoTranslator |
| Text baked into images and video | Sprites, for example `loc_104191_name` | Not surveyed | Texture replacement, likely last |

**Correction:** on 2026-11-06 this page first called XUnity a good fit for "menus". That was wrong: **XUnity cannot reach most menus**, because they are not Unity UI.

## Decision for you: where do translations come from?

| Source | Good | Bad |
|---|---|---|
| Online service (Google, DeepL, Bing) through XUnity | Quick to try for Unity UI | Game text goes to a third party. Limited to 8,000 requests per session (200 characters each by default), so not for bulk story work. Quality with Geass terms is doubtful |
| Local LLM | Private, no per-request cost | Needs a model and an adapter. Quality varies |
| Offline batch with a glossary, then spot-checked | Best consistency, fits the JSON route. Works with any translator | The most work |
| Hand-written only | Best quality | 2.84 million unique characters makes this unrealistic for the whole game |

Recommendation: an offline batch with a glossary, built from `lines.tsv` and `work/webapp/master/`, starting with the official English names, the 2,316 speaker names and the places. A batch through a paid API or a person has a real cost at this volume, so it is worth starting with one chapter.

## Open questions

1. Does the game start normally with BepInEx through DMM? Needs a test that changes the game folder.
2. Do the planned JSON and web view hooks work in practice? Needs a plugin and a live test.
3. Would the server or DMM react to a modded client? Native code and server side are unknown.
4. How much text is baked into images? Not surveyed.
5. Do translated lines fit the text boxes?
