# Text baked into images

Updated 2026-11-10. Audience: you and Claude. Related: [Translation plan](20-translation-plan.md), [Web files](36-web-files-and-requests.md).

Images with Japanese text cannot be translated by changing a string. They must be redrawn. Counted by eye on contact sheets (no text recognition), so the numbers are estimates.

## In short

| Side | Images | With Japanese text |
|---|---|---|
| Web images (menus) | 2,177 | **about 620** (28 %, range 550 to 690) |
| Unity textures (battle UI, gacha banners, loading screens, game folder) | all UI groups, art sampled | **about 120 to 130** |

About 410 more web images carry only Latin text or digits (`BATTLE CLEAR`, `1st`, rank letters), which need no translation to English.

## Web images

Method: `scripts/image_sheets.py` grouped the images by file name, and 510 of them were viewed (sheets in `work/image-review/`, private).

| Group | Images | Japanese text (estimate) |
|---|---|---|
| Name ends in `_JP` | 265 | 250 (big words like `ストーリークリア`, tab headers, mode banners) |
| No keyword in the name | 686 | 303 (79 help panels in `navi/`, 75 emblem plates, 36 chat stickers, event art) |
| Banners and logos | 61 | 25 (gacha banners, event headers) |
| `ttl_` or `title` | 38 | 13 |
| Buttons | 188 | 13 (most button labels are real HTML text) |
| Backgrounds and frames | 495 | 16 (very uncertain, 30 viewed) |
| `text_`, numbers, icons | 444 | 0 (digits and English words) |

- **No language switch exists for images.** The `_JP` names are written directly into CSS and templates. A replacement must keep the path.
- **With our own server** a translated image can simply be served under the same path (*inferred*).
- New events add new images, so this is an ongoing cost.

## Unity textures (2026-11-10)

Method: `scripts/bundle_textures.py` drew sheets of the textures in the bundle cache and the game folder, plus a list of all 4,500 sprite names in the UI groups. Output in `work/bundle-textures/`.

| Group | Size | Japanese text |
|---|---|---|
| `_JP` sprites in the battle UI atlases | 43 | **42**: hexagon buttons and labels (`キャンセル`, `出撃`, `撤退`, `発動中`, `装備中`) |
| Gacha banners (`gachatop/scout_img_*`) | 57 | **about 37** (`★4 パイロット確定`, `ピックアップ`) |
| Loading screens | 17 | **17** (a place name and a paragraph of lore) |
| Game folder (`.assets` files) | 155 | **about 12**: four prologue lines (`選択肢はふたつしかない──`), the titles `プレイヤー名入力` and `プレイヤー選択`, about six game logos |
| Battle UI prefabs | 188 | a few small labels (`侵入`, `撃退`, `パイロット`), probably copies of atlas sprites |
| Quest map name plates (`loc_*_name`) | 374 | 0, **already English** (`Shinjuku Ghetto`, `Tokyo Settlement`) |
| Icons, traps, props, stills, backgrounds, pilots, raw image bundles | about 32,000 (sampled) | 0 seen |

- These sit inside bundles or the game folder, so they cannot be swapped by serving a file. A replacement needs XUnity's texture swap or rebuilt bundles (both untested).
- Limits: the art groups were only sampled, and small text on the battle header bars was hard to read at thumbnail size.

## Next steps

Decide the image workflow with the translator: who redraws, which format, how the images get in (our server for web images, XUnity for textures).
