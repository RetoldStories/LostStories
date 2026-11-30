"""Build labelled contact sheets of the web images, grouped by what their file names suggest.

Command: cgls translation image-sheets <out dir> [group ...]
Reads: local/work/web/cache-web/web/image and local/work/web/fetched/web/image (a file in both counts once).
Writes: <out dir>/<group>_NN.png (30 images per sheet, 5 columns, index number in the corner)
and <out dir>/<group>_NN.txt (index, file name, size). Groups: jp, text, ttl, banner, number,
btn, icon, bg, none (no keyword in the name). The sample is drawn with a fixed seed, so the same
inventory gives the same sheets. Used for the survey in docs/game/20-translation.md: look at the
sheets and count by eye, the script does no text recognition.
"""
import os
import random
import re
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw

from cgls.paths import WEB_CACHE_FILES, WEB_FETCHED

ROOTS = [WEB_CACHE_FILES / "web" / "image", WEB_FETCHED / "web" / "image"]
TAGS = {
    "jp_suffix": r"_JP(\.|_)",
    "text_": r"(^|/|_)text",
    "ttl_": r"(^|/|_)ttl",
    "title": r"title",
    "logo": r"logo",
    "banner": r"banner|announce",
    "number": r"number|num_",
    "btn_": r"(^|/)btn",
    "icon": r"(^|/)icon",
    "bg": r"(^|/)bg|background|frame|line|base|pnl|panel",
}
CW, CH, COLS, PER = 256, 144, 5, 30
# (path below image/, file, width, height, tags)
type Row = tuple[str, str, int, int, list[str]]
BACKGROUND = (112, 112, 112)


def inventory() -> list[Row]:
    seen: dict[str, str] = {}
    for root in ROOTS:
        for folder, _, files in os.walk(root):
            for name in files:
                path = os.path.join(folder, name)
                seen.setdefault(os.path.relpath(path, root).replace(os.sep, "/"), path)
    rows: list[Row] = []
    for rel, path in sorted(seen.items()):
        try:
            width, height = Image.open(path).size
        except OSError:
            width = height = 0
        rows.append((rel, path, width, height, [k for k, rx in TAGS.items() if re.search(rx, rel, re.I)]))
    return rows


def groups_of(rows: list[Row]) -> dict[str, list[Row]]:
    random.seed(17)

    def pick(test: Callable[[Row], bool], count: int | None = None) -> list[Row]:
        chosen = [r for r in rows if test(r)]
        random.shuffle(chosen)
        return chosen if count is None else chosen[:count]

    return {
        "jp": pick(lambda r: "jp_suffix" in r[4], 90),
        "text": pick(lambda r: "text_" in r[4] and "jp_suffix" not in r[4], 60),
        "ttl": pick(lambda r: ("ttl_" in r[4] or "title" in r[4]) and "jp_suffix" not in r[4], 60),
        "banner": pick(lambda r: "banner" in r[4] or "logo" in r[4], 60),
        "number": pick(lambda r: "number" in r[4] and "jp_suffix" not in r[4], 30),
        "btn": pick(lambda r: "btn_" in r[4] and "jp_suffix" not in r[4] and "text_" not in r[4], 60),
        "icon": pick(lambda r: "icon" in r[4] and "jp_suffix" not in r[4] and "text_" not in r[4], 30),
        "bg": pick(lambda r: "bg" in r[4] and not any(x in r[4] for x in ("jp_suffix", "text_", "btn_", "icon")), 60),
        "none": pick(lambda r: not r[4], 120),
    }


def sheet(items: list[Row], out: Path, name: str) -> None:
    height = (len(items) + COLS - 1) // COLS
    image = Image.new("RGB", (CW * COLS, CH * height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    index: list[str] = []
    for i, (rel, path, width, high, _) in enumerate(items):
        x, y = (i % COLS) * CW, (i // COLS) * CH
        try:
            source = Image.open(path)
            source.seek(0)
            thumb = source.convert("RGBA")
            thumb.thumbnail((CW - 6, CH - 6))
            image.paste(thumb, (x + 3 + (CW - 6 - thumb.width) // 2, y + 3 + (CH - 6 - thumb.height) // 2), thumb)
        except OSError:
            draw.text((x + 10, y + 60), "ERR", fill=(255, 0, 0))
        draw.rectangle((x, y, x + 24, y + 13), fill=(0, 0, 0))
        draw.text((x + 2, y + 1), str(i + 1), fill=(255, 255, 0))
        draw.rectangle((x, y, x + CW - 1, y + CH - 1), outline=(60, 60, 60))
        index.append("%d\t%s\t%dx%d" % (i + 1, rel, width, high))
    image.save(os.path.join(out, name + ".png"))
    with open(os.path.join(out, name + ".txt"), "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(index))


def main(out: Path, wanted: list[str]) -> None:
    os.makedirs(out, exist_ok=True)
    groups = groups_of(inventory())
    for group in wanted or groups:
        items = groups[group]
        for start in range(0, len(items), PER):
            sheet(items[start:start + PER], out, "%s_%02d" % (group, start // PER + 1))
    print({g: len(v) for g, v in groups.items()})
