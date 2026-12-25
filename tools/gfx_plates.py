#!/usr/bin/env python3
"""Draw the name plates under the portraits of the relation charts (g2d/lp0*.txp).

    python -X utf8 tools/gfx_plates.py [--tsv gfx/plates.tsv] [--out gfx/out/plates]

Each TSV row is IMAGE.CELL<TAB>name. The plate is the bottom of the picture; the Japanese comes off by inpainting the
paper, the name goes on in fonts/narrow.txt, centred in the space right of the coloured tab. A name that does not fit
is an error: no abbreviations (D4)."""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import build  # noqa: E402
import gfx  # noqa: E402

ROOT = gfx.ROOT
LEFT, RIGHT = 11, 76  # columns of the paper right of the tab
SPACE = 2


def pixel_font(path):
    """{character: rows of 0/1} of a latin.txt-style sheet with any number of rows."""
    out = {}
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        lines = [line for line in block.splitlines() if line and not line.startswith(";")]
        if not lines:
            continue
        for i, name in enumerate(lines[0][2:].split(" ")):
            out[name] = np.array([[c == "#" for c in row.split(" ")[i]] for row in lines[1:]])
    return out


def line(font, text, space=SPACE):
    """Bitmap of a line of text."""
    out = np.zeros((len(next(iter(font.values()))), 200), bool)
    x = end = 0
    for char, after in zip(text, text[1:] + " "):
        if char == " ":
            x += space + 1
            continue
        glyph = font[char]
        end = x + glyph.shape[1]
        out[:, x:end] |= glyph
        x = end + 1 - (char in "TY" and after in "aeo")
    return out[:, :end]


def clash(before, after, sign):
    """Did a pixel get much lighter (sign 1) or darker (-1: a letter now stands there)?"""
    return sign * (sum(after[:3]) - sum(before[:3])) > 150


def draw(picture, text, font, space, shift):
    """The plate picture (RGBA) with its lettering replaced; None if the shift pushes the name off the paper."""
    a = np.array(picture)
    top = a.shape[0] - 24 + 1  # the plate is the last 24 rows; its paper is rows 1-13 of them
    paper = a[top:top + 13, LEFT:RIGHT, :3].copy()
    light = paper.astype(int).sum(2)
    dark = (light < np.median(light) - 45).astype(np.uint8)
    reds = [c for c in map(tuple, paper.reshape(-1, 3).astype(int)) if c[0] - c[1] >= 20]
    ink = min(reds, key=sum)
    # only pixels near lettering change: the rest of the plate stays as it was
    clean = cv2.inpaint(paper, cv2.dilate(dark, np.ones((3, 3), np.uint8)), 2, cv2.INPAINT_TELEA)
    word = line(font, text, space)
    h, w = word.shape
    x, y = (RIGHT - LEFT - w) // 2 + shift, 3
    if not 0 <= x <= RIGHT - LEFT - w:
        return None
    clean[y:y + h, x:x + w][word] = ink
    a[top:top + 13, LEFT:RIGHT, :3] = clean
    return Image.fromarray(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tsv", type=Path, default=ROOT / "gfx" / "plates.tsv")
    ap.add_argument("--out", type=Path, default=gfx.ART / "plates")
    a = ap.parse_args()
    font, image = pixel_font(ROOT / "fonts" / "narrow.txt"), build.Image(build.ROM.read_bytes())
    sheets, drawn = {}, {}
    a.out.mkdir(parents=True, exist_ok=True)
    rows = [row.split("\t") for row in a.tsv.read_text(encoding="utf-8").splitlines() if row]
    texts = dict(rows)
    for name, text in rows:
        image_name, cell = name.split(".")
        sheet = sheets.setdefault(image_name, None) or gfx.load(image.files, image_name)
        sheets[image_name] = sheet
        where, settled = sheet.cells[int(cell)][1], drawn.setdefault(image_name, {})
        others = {spots[0][0] for k, (_, w) in enumerate(sheet.cells) if k != int(cell) and texts.get(
            f"{image_name}.{k}", text) != text for spots in w.values()}  # shared with a cell that says something else
        blank = sheet.picture(int(cell))
        for space, shift in sorted(((s, x) for s in range(SPACE + 1) for x in range(-20, 21)),
                                   key=lambda v: (-v[0], abs(v[1]))):
            picture = draw(blank, text, font, space, shift)
            if picture and not any(spots[0][0] in others and clash(blank.getpixel(spot), picture.getpixel(spot), -1)
                                   for spot, spots in where.items()):
                break
        else:
            raise SystemExit(f"{name}: {text!r} does not fit on the tiles that are this plate's own")
        # cells of one image share plain paper tiles: a pixel an earlier cell has settled keeps that colour
        for spot, spots in where.items():
            picture.putpixel(spot, settled.setdefault(spots[0][0], picture.getpixel(spot)))
        picture.save(a.out / f"{name}.png")
    print(f"{len(rows)} plates -> {a.out}")


if __name__ == "__main__":
    main()
