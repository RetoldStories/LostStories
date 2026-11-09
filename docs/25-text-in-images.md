# Text baked into images

Date: 2026-11-09. Audience: you and Claude. Related: [Translation plan](20-translation-plan.md), [Menus and master data](22-menus-and-master-data.md), [Unity UI and fonts](23-unity-ui-and-fonts.md), [Web files and fetch log](46-web-files-and-fetch-log.md).

**Question:** how much text is baked into images, so it cannot be translated by changing a string? **Scope:** the web images only (the `/web/image/` files the menus load). Textures inside the Unity asset bundles were **not** surveyed, see the limits.

## Result first

- **About 620 of the 2,177 local web images (28 %) contain Japanese text.** The 95 % interval from the sampling is roughly 550 to 690. These would have to be redrawn to translate the menus.
- **About 410 more (19 %) contain only Latin text, digits or rank letters** (`BATTLE CLEAR`, `SUCCESS`, `1st`, `S`, `A`, `B`, `SKILL Lv +1`). They need no translation to English.
- **About 1,150 (53 %) contain no text:** icons, frames, bars, backgrounds, item art.
- **Four groups hold almost all of the Japanese text:** images with the suffix `_JP` (265, 94 % of the viewed ones), help and navigation panels `navi/` (79), emblem plates `common/emblem/user_emblem_*` (75), chat stickers `common/chat/stamp/` (36), plus event art and gacha banners (logos, pick-up banners, event headers).
- **Button and tab labels are mostly real text, not images.** Of 60 viewed buttons, only 4 had Japanese text and 8 had English words. The label of most buttons is HTML text and can be translated with the strings.
- **No localisation hook exists for images.** The `_JP` names are written directly into at least 51 CSS and template files, and no JS module builds them. Only 24 of the 265 `_JP` images have a plain twin without the suffix (for example `text_storyclear` next to `text_storyclear_JP`). No other language suffix exists (`_EN` and so on were searched for).

## Method

1. **Inventory:** the web images in `work/cache-web/web/image` and `work/fetched/web/image`, counted once per path: **2,177 files** (2,174 WebP, 3 GIF).
2. **Strata by file name** (first match wins): `_JP` suffix, `text_`, `ttl_` or `title`, `banner` or `logo`, `number`, `btn_`, `icon`, `bg` (also `frame`, `line`, `base`, `pnl`, `panel`), and everything else.
3. **Contact sheets** with `scripts/image_sheets.py` (30 labelled thumbnails per sheet, fixed random seed). I looked at **17 sheets, 510 images**, by eye and counted what contains Japanese text, only Latin text or digits, or no text. There was **no text recognition**, no OCR tool was installed.
4. **Estimate:** the share found in each stratum's sample, scaled to the stratum's size, summed. The interval is the sampling error only. My own counting mistakes are not in it, mostly in tiny text.

The sheets, their index files and my labels for the "everything else" group are in `work/image-review/` (private working data, ignored by git). Two groups were only partly viewed: `ttl_` (30 of 38) and `bg` (30 of 495).

## Results by group

| Group (file name) | Images | Viewed | Japanese text | Latin or digits only | Estimated Japanese |
|---|---|---|---|---|---|
| `_JP` suffix | 265 | 90 | 85 (94 %) | 0 | 250 |
| `text_` without `_JP` | 208 | 60 | 0 | 60 (all) | 0 |
| `ttl_` or `title` | 38 | 30 | 10 (33 %) | 1 | 13 |
| `banner` or `logo` | 61 | 60 | 25 (42 %) | 0 | 25 |
| `btn_` | 188 | 60 | 4 (7 %) | 8 | 13 |
| `icon` | 235 | 30 | 0 | 4 | 0 |
| `bg` and similar | 495 | 30 | 1 (3 %) | 6 | 16 |
| `number` (all others are in `text_`) | 1 | 30 | 0 | 30 (all) | 0 |
| **No keyword in the name** | 686 | 120 | **53 (44 %)** | 7 | **303** |
| **Total** | **2,177** | 510 | | | **about 620** |

What each group looked like:
- **`_JP` images:** big gold or white Japanese words on transparent backgrounds (`ストーリークリア`, `達成!!`, `防衛失敗`, `イベント結果`), tab and header bars (`ttl_*_JP`) and mode banners (遠征, デイリー, チャレンジ). Many also bake in an English line (`EXPEDITION`, `ACHIEVED LIMIT BREAK MAX`). The few without visible text were empty bars.
- **`text_` without `_JP`:** digits in several fonts and colours, ordinals (`1st`, `12th`), rank letters, and English words (`BATTLE CLEAR`, `SUCCESS`, `RANK UP`, `SKIP CLEAR`, `LEAGUE RANK`, `REMODEL`, `EXCELLENT`, `STAGE CLEAR`, `st TEAM`, `MALE`). All Latin.
- **`ttl_` and `banner`:** gacha logos and banners with large kana and kanji (`選択式ピックアップスカウト`, `通常スカウト`, `チケットスカウト`), event shop and mission headers, the game logo, and a few screenshots with small interface text. The rest are plain bars and icons.
- **No keyword in the name (the surprise):** 79 `navi/` help panels (tutorial pictures with Japanese captions), 75 emblem plates with the title in Japanese (`純血派`, `黒の騎士団団員`), 36 chat stickers with a Japanese shout, and event art (logos such as `バレンタインエール!`, pick-up labels `★4 選択式 PICK UP!!`, catch images). Of 120 viewed, the sample also held 3 with English words only (`ARENA`, `STORY EVENT`, `MULTI TACTICS`) and 4 with only digits. 60 had no text.
- **Icons and backgrounds:** no Japanese except one tiny notice line on a birthday panel. English words appear (`SKILL Lv +1`, `MVP`, `1DAY`, `TOTAL LOGIN`, `DEFAULT`, `NORMAL HARD EXTRA`).

## What it means for the translation

- **Replacing about 620 images is real art work**, not a text job. Some stay simple (a gold word on a transparent background), some are logos or tutorial pictures with captions.
- **Reuse is not possible:** the 24 plain twins are English words that stay, there is no English variant of the other `_JP` images.
- **Delivery is easy with our own server** (inferred, not tested): the game loads these images from `/web/image/<path>`, so a translated image can be served under the same path. The names are hard-coded in CSS and templates, so a replacement must keep the path. The CSS and templates would only need changes where the image size differs.
- **The list is a floor.** Events add new banners, logos and stickers all the time (the cached announcement images alone name 201 more files that are not local), so this is an ongoing cost.

## Limits

- **Unity textures were not surveyed.** The asset bundles hold sprite and texture assets that can carry text too (for example `loc_104191_name`, a texture that suggests localised text, see [Bundles and catalog](11-bundles-and-catalog.md)). Counting them needs a UnityPy pass over the UI bundles. That is the next step for a complete answer.
- **The set is what this account loaded plus what was fetched.** Images of events that never ran in the cache, the 201 announcement images and later events are not included.
- **Eye counts:** small text on tutorial screenshots and on panels was counted when visible at thumbnail size (256 px wide). Some very small text may be missed, and the `bg` stratum rests on only 30 of 495 images, so its 16 estimated images are very uncertain. The overall interval is therefore a bit optimistic.
- **Latin text** was not checked for spelling or meaning. Whether English words baked into images should be kept, replaced or are fine for an English version is a decision for the translator.

## The English version (not pursued)

The game had a global English release that shut down (see [Existing tooling](32-existing-tooling.md)). By your decision (2026-11-09) it is ignored for the translation. It may only serve as a **visual reference** when the translated images are made, for example how a banner or a logo was laid out in English. Nothing from it is searched for, requested or reused as text.

## Next steps

1. Survey the textures in the Unity UI bundles the same way (sample by name, build sheets, count by eye). Needs no approval, it is a read-only pass over the bundles already extracted.
2. Decide the workflow for images (who redraws, which format, how the replacement is served) together with the translator. The tool side is the offline server or a texture replacement in XUnity ([XUnity setup](24-xunity-setup.md)).
3. Re-run `scripts/image_sheets.py` when the missing announcement images and later events are added.
