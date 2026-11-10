# Story text

Updated 2026-11-10. Audience: you and Claude. Related: [Translation](20-translation-plan.md), [Story engine and scenes](52-story-and-presentation.md).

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

Rules from the format:

- Keep `[HERO_NAME]`. Keep both sides of `%male%female%` balanced, even if they are the same in English.
- Ruby is rare and can be dropped. An English line must not contain `[`, `:`, `]` in that order.
- Speaker names (2,316) and places suit a glossary.
