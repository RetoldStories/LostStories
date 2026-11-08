# Story text

Date: 2026-11-06, updated 2026-11-08. Audience: you and Claude. Related: [Translation plan](20-translation-plan.md), [Code findings](13-code-findings.md).

## Volume of story text

Measured 2026-11-06 from all 11,404 JSON bundles (all parsed, no errors). Table: `work/story/lines.tsv`, written by `scripts/export_story_text.py`.

| Measure | Count |
|---|---|
| Strings with Japanese | 216,033 |
| **Unique strings** | **110,073 (2,840,786 characters)** |
| All strings, characters | 3,507,586 |
| Dialogue (`serif`) in story scripts | 94,943, of which 52,339 have a voice id |
| Speaker names | 84,530 uses, 2,316 unique |
| Place names (`place`) | 4,207 |
| Character voice lines (`Json/Live2dCommand`) | 32,077 |

Biggest story groups by string count: `main` 91,998, `storyevent` 50,125, `live2dcommand` 32,077, `akito` 12,963, `entangle` 8,792, `bondslevel` 7,744, `another` 5,810.

No `en` key appears anywhere, and a search for English-looking sentences found none, so the JSON holds no leftover English from the global version (the sentence search is a simple pattern). `place` has a field named `jp`, the only hint of a multi-language design.

## Format of a story line (verified)

```json
{"serif":{"text":"今日も用事があって……","id":40,"speaker":{"text":"[HERO_NAME]"},"size":"m","voiceId":"cue_1"}}
```

| Marker | Meaning | Strings |
|---|---|---|
| `%僕%私%` | Male and female wording, chosen by `PlayerInfoReplacer` with the pattern `%male%female%` | 3,307 |
| `[HERO_NAME]` | Player's name | 761 |
| `[base:reading]` | Ruby, for example `[武士:もののふ]` | 137 |
| `<color="white">...</color>` and other tags | TextMeshPro rich text | 68 |

`id` in `serif` and `textId` in `narration` number the lines within a file, which makes file plus id a candidate key for a translation table (not checked for uniqueness). Some voice cues are gendered, for example `..._Male_Hero`.

Each story has an entry file listing its `command`, `voice` and `transform` files. Scripts: `GameEngine.Addresses/Adv.cs`. Text classes: `GameEngine.Command/TextInfo.cs`, `GameEngine.Adv/AdvTextInfo.cs`.

## Why story text should be swapped in the JSON

Lines are built by appending to `_textMesh.text`, and the player's name is inserted during display (`Common/TextMeshAttachedRubyBase.cs`, `Common.PlayerInfo/RubyTextOneByOneBase.cs`). XUnity sees the text at that late stage, so lines may arrive partial or personalized (inference, untested).

If a plugin swaps text in the JSON before it is parsed, the game's own handling still works: markers, typewriter, voice and name insertion. The hook candidate is the parsing in `GameEngine.Adv/AdvStartUpAsset.cs` and `Zero.Live2d/Live2dCommandJsonProvider.cs`. Bundles on disk are not edited.

Translation rules that follow from the format:

- Keep `[HERO_NAME]`, and keep or translate both sides of `%male%female%`. English often needs no split, but the markers must stay balanced.
- Ruby is rare, so it can be removed or rewritten. A `[`, `:` and `]` in that order in an English line would be read as ruby.
- Speaker names (2,316) and places suit a glossary.
