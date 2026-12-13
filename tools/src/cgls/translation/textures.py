"""Inventory the textures in Unity bundles and build contact sheets to look for baked-in text.

Command: cgls translation textures <out dir> <group>[:<sample>] ...
<group> is a bundle id prefix from data/research/game/index/bundles.tsv (for example sprite_assets_ui/sprites),
or "install" for the .assets and level files of the game folder. <sample> limits the number of bundles
(fixed seed), all bundles when left out. Reads the game cache and game folder read-only (bytes are
loaded into memory, nothing is written there).
Writes <out dir>/textures.tsv (group, bundle, texture, width, height, sheet, index) and
<out dir>/sheets/<group>_NN.png plus .txt (30 textures per sheet, index number in the corner).
Textures smaller than 32 px on both sides are listed but left off the sheets. Same method as
image_sheets.py: look at the sheets and count by eye, no text recognition.
"""
import csv
import random
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import UnityPy
from PIL import Image, ImageDraw

from cgls.paths import BUNDLE_CACHE as CACHE, BUNDLES_TSV, DATA
CW, CH, COLS, PER = 256, 144, 5, 30
BACKGROUND = (112, 112, 112)


def bundles(prefix: str, sample: int) -> list[tuple[str, str]]:
    """(display name, file path) of the install files or of a bundle group."""
    found: list[tuple[str, str]]
    if prefix == "install":
        found = sorted((p.name, str(p)) for p in DATA.iterdir()
                       if p.suffix == ".assets" or p.name.startswith("level") and not p.suffix)
    else:
        found = []
        with open(BUNDLES_TSV, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                n = r["bundle_id"].replace("{Zero.Config.Environment.URL}/", "")
                if n.startswith(prefix + "/") and r["exists"] == "1":
                    found.append((n, str(CACHE / r["cache_file"])))
    random.seed(17)
    if sample and sample < len(found):
        found = sorted(random.sample(found, sample))
    return found


def textures(path: str) -> Iterator[tuple[str, int, int, Image.Image]]:
    # install files keep pixels in .resS side files, so they must be loaded by path (read-only)
    # UnityPy has no type information: its objects are Any.
    env: Any = UnityPy.load(path if path.startswith(str(DATA)) else Path(path).read_bytes())
    for o in env.objects:
        if o.type.name == "Texture2D":
            try:
                t = o.read()
                yield t.m_Name, t.m_Width, t.m_Height, t.image
            except Exception:
                continue


def sheet(items: list[Image.Image], out: Path, name: str) -> None:
    image = Image.new("RGB", (CW * COLS, CH * ((len(items) + COLS - 1) // COLS)), BACKGROUND)
    draw = ImageDraw.Draw(image)
    for i, thumb in enumerate(items):
        x, y = (i % COLS) * CW, (i // COLS) * CH
        image.paste(thumb, (x + 3 + (CW - 6 - thumb.width) // 2, y + 3 + (CH - 6 - thumb.height) // 2), thumb)
        draw.rectangle((x, y, x + 24, y + 13), fill=(0, 0, 0))
        draw.text((x + 2, y + 1), str(i + 1), fill=(255, 255, 0))
        draw.rectangle((x, y, x + CW - 1, y + CH - 1), outline=(60, 60, 60))
    image.save(out / (name + ".png"))


def main(out: Path, specs: list[str]) -> None:
    (out / "sheets").mkdir(parents=True, exist_ok=True)
    rows: list[list[str | int]] = []
    for spec in specs:
        prefix, _, sample = spec.partition(":")
        group = prefix.replace("/", "_")
        thumbs: list[Image.Image] = []
        index: list[str] = []
        for bundle, path in bundles(prefix, int(sample or 0)):
            try:
                found = list(textures(path))
            except Exception as x:
                rows.append([group, bundle, "error: %s" % str(x)[:60], 0, 0, "", ""])
                continue
            for name, w, h, img in found:
                if w < 32 and h < 32:
                    rows.append([group, bundle, name, w, h, "", ""])
                    continue
                thumb = img.convert("RGBA")
                thumb.thumbnail((CW - 6, CH - 6))
                n = len(thumbs)
                sheet_name = "%s_%02d" % (group, n // PER + 1)
                rows.append([group, bundle, name, w, h, sheet_name, n % PER + 1])
                index.append("%d\t%s\t%s\t%dx%d" % (n % PER + 1, bundle, name, w, h))
                thumbs.append(thumb)
        for start in range(0, len(thumbs), PER):
            name = "%s_%02d" % (group, start // PER + 1)
            sheet(thumbs[start:start + PER], out / "sheets", name)
            with open(out / "sheets" / (name + ".txt"), "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(index[start:start + PER]))
        print(group, "textures on sheets:", len(thumbs), "sheets:", (len(thumbs) + PER - 1) // PER, flush=True)
    with open(out / "textures.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["group", "bundle", "texture", "width", "height", "sheet", "index"])
        w.writerows(rows)
