# Story text

Updated 2026-11-12. Audience: you and Claude. Related: [Translation](20-translation-plan.md), [Story engine and scenes](52-story-and-presentation.md).

## Volume

Measured from all 11,404 story JSON bundles. Table: `work/story/lines.tsv` (`scripts/export_story_text.py`).

| Measure | Count |
|---|---|
| Strings with Japanese | 216,033 |
| **Unique strings** | **110,073 (2,840,786 characters)** |
| Dialogue lines (`serif`) | 94,943, of which 52,339 are voiced |
| Speaker names | 84,530 uses, 2,316 unique |
| Place captions | 4,207 |
| Character voice lines (`Json/Live2dCommand`) | 32,077 |

Biggest groups: main story 91,998 strings, story events 50,125, character voice lines 32,077, Akito 12,963, Entangle 8,792, bonds 7,744, other stories 5,810.

The JSON holds no English. The only hint of a multi-language design is the field `place.jp`.

## Format of a line

```json
{"serif":{"text":"今日も用事があって……","id":40,"speaker":{"text":"[HERO_NAME]"},"size":"m","voiceId":"cue_1"}}
```

| Marker | Meaning | Strings |
|---|---|---|
| `%僕%私%` | Male and female wording (`%male%female%`), chosen at display | 3,307 |
| `[HERO_NAME]` | The player's name | 761 |
| `[base:reading]` | Ruby (reading aid), for example `[武士:もののふ]` | 137 |
| `<color="white">...</color>` | TextMeshPro rich text | 68 |

Each story has an entry file that lists its `command`, `voice` and `transform` files. Loader: `GameEngine.Addresses/Adv.cs`.

## How a translation should get in

Swap the text **in the JSON before the game parses it** (hook candidates: `GameEngine.Adv/AdvStartUpAsset.cs`, `Zero.Live2d/Live2dCommandJsonProvider.cs`). The game then still handles markers, the typewriter effect, voices and the name. A display-time hook such as XUnity would see lines in pieces and with the player's name already inserted (*inferred*). Bundles on disk stay unchanged.

### Two routes into the game (2026-11-12)

**Decided 2026-11-12: route B, a BepInEx plugin of our own.** Route A stays documented as a fallback, for example for a quick check that a line fits. Both use the same export, translation file and import.

| | A: replace the JSON in the cached bundles | B: BepInEx plus our own plugin |
|---|---|---|
| How | Copy the bundle to `work/`, swap the text with UnityPy, write it back under the same file name in `LocalLow\Unity\dmm_ロススト` | Swap the JSON in memory before the game parses it (hooks above) |
| Code in the game | None | Loader and plugin |
| Game files | **Changed** (needs your OK; the backup covers them) | Unchanged |
| Game updates a story, or the game clears its cache (`Caching.ClearCache`) | That story is Japanese again until patched again | Not affected |
| Undo | Put the originals back | Remove the plugin |
| New events | Patch again after each download | Translated as soon as the file has the lines |
| Translator workflow | Repack, write, restart for every change | Reload the translation file while the game runs |
| Text outside the story JSON (code strings, movie captions) | Code strings not reachable | Reachable from the same plugin |
| Risks | Changes game data | Loader in the game folder; DMM start untested; a game update can break hooks |

**Why route A should work** (verified from the catalog and the code, untested in the game): all 11,404 story bundles have `m_Crc: 0` and `m_UseCrcForCachedBundles: false` in `Json_catalog.json`, and `Zero.Common/ResourceManager.cs` uses Unity's normal cache with no MD5, SHA or CRC check of cached files. First test, once you agree: patch line 20 of `StoryEvent_1370_01_1_0` and open it in the game.

### Example: one episode

`StoryEvent_1370_01_1_0` (event 1740, episode 1) is a 303-byte header listing the command files, plus `StoryEvent_1370_01_1_0_command.json` (44 KB, 7 groups, 563 commands, 81 of them `serif`). Translatable fields: `serif.text`, `serif.speaker.text`, `place.jp`. Each `serif` has an `id` (20, 30, 50, ...) that, together with the story id, is a stable key for the translation file.

Story episodes are started by id from the quest data (`startStoryNo`, for example `StoryEvent_1370_01_1_0`). All 935 ids that local quests name exist in the story bundles ([Events, quests and battle data](47-events-and-quests.md)).

Rules from the format:

- Keep `[HERO_NAME]`. Keep both sides of `%male%female%` balanced, even if they are the same in English.
- Ruby is rare and can be dropped. An English line must not contain `[`, `:`, `]` in that order.
- Speaker names (2,316) and places suit a glossary.
