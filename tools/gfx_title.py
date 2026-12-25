#!/usr/bin/env python3
"""Draw the title menu (g2d/tit001.txp) in English.

    python -X utf8 tools/gfx_title.py

Each entry has a gray look (idle), an orange one with a cream edge on red splatter (selected) and, for four of them,
a red one (pressed) that shows the gray look's own tiles. The words are placed once, in the gray cell's coordinates,
and moved by the offset the original lettering has in the colour cell. The splatter is rebuilt under the old letters
from its own visible outline."""
import collections
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

NAME, GROUP = "tit001", "title"
FONT = str(gfxkit.ROOT / "fonts" / "CaveatBrush.ttf")
S = 4  # supersampling

# gray cell, orange cell, red cell, offset of the lettering in the orange cell, words as (text, x, cap top, width, cap)
ENTRIES = [
    (0, 1, 13, (3, 10), [("New", 2, 4, 42, 20), ("Game", 9, 30, 53, 20)]),
    (2, 3, 14, (2, 6), [("Continue", 1, 18, 62, 23)]),
    (4, 5, 15, (3, 6), [("Options", 3, 15, 82, 28)]),
    (6, 7, 16, (3, 6), [("Sound", 2, 4, 50, 20), ("Archive", 3, 31, 59, 20)]),
    (8, 9, None, (5, 16), [("Prologue", 2, 10, 52, 18)]),
    (10, 11, None, (-1, 7), [("Scenario", 2, 6, 66, 20), ("Select", 16, 32, 52, 20)]),
    (17, 18, None, (9, 5), [("Back", 2, 6, 36, 19)]),
]
PROMPT = (12, [("Press START or", 29, 5, 126, 13), ("touch the screen", 11, 22, 162, 13)])


def coverage(words, size, offset=(0, 0), grow=0.0):
    """Ink coverage 0..1 of the words on a picture of `size`, widened by `grow` pixels."""
    big = Image.new("L", (size[0] * S, size[1] * S), 0)
    face = ImageFont.truetype(FONT, 160)
    cap = -face.getbbox("H", anchor="ls")[1]
    for string, x, y, w, h in words:
        left, top, right, bottom = face.getbbox(string, anchor="ls")
        line = Image.new("L", (right - left, bottom - top), 0)
        ImageDraw.Draw(line).text((-left, -top), string, 255, face, "ls")
        sx, sy = w * S / line.width, h * S / cap
        line = line.resize((w * S, round(line.height * sy)), Image.LANCZOS)
        big.paste(255, ((x + offset[0]) * S, (y + offset[1]) * S + round(top * sy) + h * S), line)
    a = np.array(big)
    a = (a >= 128).astype(np.uint8) * 255
    radius = round((grow + 0.3) * S)  # 0.3 px: the brush is thin at this size
    a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1,) * 2))
    return cv2.resize(a, size, interpolation=cv2.INTER_AREA) / 255.0


def paint(a, colour, mask):
    """Ink over an RGBA int array that may be see-through: the build has no half alpha."""
    solid = a[..., 3] >= 128
    m = mask[..., None]
    mixed = np.where(solid[..., None], a[..., :3] * (1 - m) + np.array(colour) * m, colour)
    on = mask > 0
    a[..., :3] = np.where((on & (solid | (mask >= 0.5)))[..., None], mixed, a[..., :3])
    a[..., 3] = np.where(solid | (mask >= 0.5), 255, 0)


def common(a, test):
    pixels = [tuple(int(v) for v in p[:3]) for p in a.reshape(-1, 4) if p[3] and test(*(int(v) for v in p[:3]))]
    return collections.Counter(pixels).most_common(1)[0][0]


def splatter(picture):
    """The picture with its lettering gone: only the splatter, carried through the gaps the letters leave."""
    a = np.array(picture).astype(int)
    opaque = a[..., 3] > 0
    red = common(a, lambda r, g, b: r > 90 and g < 20 and b < 20)
    blot = opaque & (np.abs(a[..., :3] - red).sum(2) < 20)
    letters = opaque & ~blot
    hole = cv2.dilate(letters.astype(np.uint8), np.ones((3, 3), np.uint8))
    known = (blot & (hole == 0)).astype(np.uint8) * 255
    filled = cv2.inpaint(known, hole, 4, cv2.INPAINT_TELEA)
    filled = cv2.GaussianBlur(filled, (5, 5), 1.0) >= 128
    # a splatter is one pool: join the parts a wide stroke had cut apart
    pool = cv2.morphologyEx(np.pad(blot, 12).astype(np.uint8), cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))[12:-12, 12:-12]
    keep = np.where(hole > 0, filled | (pool > 0), blot)
    out = np.zeros_like(a)
    out[keep] = (*red, 255)
    return out


def lettered(picture, words, offset, edge_cream=1.7, edge_dark=3.0):
    """The selected look: splatter, dark rim, cream edge, orange letters."""
    old = np.array(picture).astype(int)
    orange = common(old, lambda r, g, b: r > 200 and 80 < g < 120 and b < 70)
    cream = common(old, lambda r, g, b: r > 230 and g > 215 and b > 200)
    a = splatter(picture)
    paint(a, (24, 8, 8), coverage(words, picture.size, offset, edge_dark))
    paint(a, (230, 205, 180), coverage(words, picture.size, offset, edge_cream))
    paint(a, cream, coverage(words, picture.size, offset, edge_cream - 0.6))
    paint(a, orange, coverage(words, picture.size, offset))
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def idle(size, words):
    """The gray look: flat gray letters, softened into a 1 px dark rim."""
    ink = coverage(words, size)
    a = np.zeros((size[1], size[0], 4), np.uint8)
    rim = cv2.dilate((ink >= 0.5).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for where, shade in ((rim, 32), (ink >= 0.2, 65), (ink >= 0.4, 90), (ink >= 0.55, 106), (ink >= 0.7, 139)):
        a[where] = (shade, shade, shade, 255)
    return Image.fromarray(a, "RGBA")


def pressed(sheet, gray, red, drawn):
    """The red look shows the gray look's tiles with another palette: translate colour for colour."""
    at = {spots[0][0]: xy for xy, spots in sheet.cells[gray][1].items()}
    old_gray, old_red = sheet.picture(gray), sheet.picture(red)
    pairs = collections.defaultdict(collections.Counter)
    for xy, spots in sheet.cells[red][1].items():
        g, r = old_gray.getpixel(at[spots[0][0]]), old_red.getpixel(xy)
        if g[3] and r[3]:
            pairs[g][r] += 1
    table = {g: c.most_common(1)[0][0] for g, c in pairs.items()}
    out = Image.new("RGBA", old_red.size, (0, 0, 0, 0))
    for xy, spots in sheet.cells[red][1].items():
        g = drawn.getpixel(at[spots[0][0]])
        if g[3]:
            near = min(table, key=lambda c: sum((x - y) ** 2 for x, y in zip(c, g)))
            out.putpixel(xy, table[near])
    return out


def main():
    sheet = gfxkit.sheet(NAME)
    for gray, orange, red, offset, words in ENTRIES:
        drawn = idle(sheet.picture(gray).size, words)
        gfxkit.save(drawn, GROUP, NAME, gray)
        gfxkit.save(lettered(sheet.picture(orange), words, offset), GROUP, NAME, orange)
        if red is not None:
            gfxkit.save(pressed(sheet, gray, red, drawn), GROUP, NAME, red)
    cell, words = PROMPT
    gfxkit.save(lettered(sheet.picture(cell), words, (0, 0), 1.6, 2.6), GROUP, NAME, cell)


if __name__ == "__main__":
    main()
