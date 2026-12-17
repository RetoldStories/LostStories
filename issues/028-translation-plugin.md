---
title: Add a translation plugin
type: Feature
state: open
status: On hold
labels: [component:plugin, area:translation]
milestone: Translation
old-id: I-20
---

A BepInEx plugin that swaps the story JSON, the battle navigation lines and
the movie captions for a local translation file while the game loads them,
and can reload the file while the game runs. On hold.

**Planned as the last phase (2026-12-17, your decision):** the public
roadmap puts the translation plugin last, after the first public
release; it stays on hold until then. It goes into the Plugins
repository, where `CglsTranslation` exists as scaffolding.

The translations are read from text files, not built into the plugin.
Researched design (2026-12-13, untested in the game): one Harmony
prefix on `ResourceManager.LoadTextAssetAsyncWithDisposable` for all
story and voice-line JSON, a prefix on `CaptionBehaviour.CaptionText`
for movie captions; TSV files keyed by file and JSON position (as
`lines.tsv`) plus a glossary keyed by Japanese text; navigation lines
and menus come translated from our server. Details and open decisions:
`docs/game/20-translation.md#plugin-design-researched-2026-12-13`.

Open (unverified): do the JSON and web view hooks work, and does the game accept the fetched `advfontmaterialdata.bundle`? See `docs/game/20-translation.md`. On hold.
