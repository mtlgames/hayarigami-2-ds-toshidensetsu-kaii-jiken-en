#!/usr/bin/env python3
"""Draw the name plates on the pictures of places (g2d/lp2*.txp).

    python -X utf8 tools/gfx_places.py

Like tools/gfx_plates.py: the Japanese comes off by inpainting the paper, the name goes on in fonts/narrow.txt in the
plate's own ink, centred right of the coloured tab. The plate is not always at the bottom, so each has its paper rect."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402
from gfx_plates import SPACE, line, pixel_font  # noqa: E402

# image, cell, name, paper of the plate right of the tab (x0, y0, x1, y1)
PLACES = [
    ("lp2100", 2, "Room 202", (11, 17, 71, 30)),
    ("lp2110", 0, "Room 202", (11, 17, 71, 30)),
    ("lp2115", 0, "The Portrait", (11, 3, 74, 16)),
    ("lp2200", 0, "JOF Case", (11, 1, 75, 14)),
    ("lp2300", 1, "The Play", (21, 64, 84, 76)),
    ("lp2305", 0, "The Play", (21, 64, 84, 76)),
    ("lp2400", 0, "Hotel", (12, 1, 75, 14)),
    ("lp2500", 0, "Kamoizumi House", (25, 55, 89, 68)),
    ("lp2600", 0, "Elevator", (24, 56, 88, 69)),
    ("lp2600", 1, "Evidence Storeroom", (20, 56, 88, 69)),
    ("lp2615", 0, "Evidence Storeroom", (20, 56, 88, 69)),
    ("lp2700", 0, "B Incident", (11, 1, 75, 14)),
    ("lp2720", 0, "Inuyama Girls' School", (5, 1, 75, 14)),
    ("lp2730", 0, "Compilation Office", (11, 1, 75, 14)),
]


def draw(picture, name, rect, font):
    x0, y0, x1, y1 = rect
    a = np.array(picture)
    paper = a[y0:y1, x0:x1, :3].copy()
    light = paper.astype(int).sum(2)
    dark = (light < np.median(light) - 45).astype(np.uint8)
    reds = [c for c in map(tuple, paper.reshape(-1, 3).astype(int)) if c[0] - c[1] >= 20]
    ink = min(reds, key=sum)
    clean = cv2.inpaint(paper, cv2.dilate(dark, np.ones((3, 3), np.uint8)), 2, cv2.INPAINT_TELEA)
    for space in range(SPACE, -1, -1):
        word = line(font, name, space)
        h, w = word.shape
        if w <= x1 - x0 - 2:  # a pixel of paper on each side
            break
    else:
        raise SystemExit(f"{name!r} is {w} px wide, the plate {x1 - x0}")
    x, y = (x1 - x0 - w) // 2, 2  # capitals on rows 2-8 of the paper, descenders below
    clean[y:y + h, x:x + w][word] = ink
    a[y0:y1, x0:x1, :3] = clean
    return Image.fromarray(a)


# images whose name is too long for the plate -> the column where the coloured tab ends
NARROW_TABS = {"lp2600": 24, "lp2615": 24, "lp2720": 12}


def narrow_tab(picture, rect, tab):
    """Take part of the coloured tab: the paper is mirrored over it."""
    x0, y0, _, y1 = rect
    a = np.array(picture)
    a[y0:y1, x0:tab] = a[y0:y1, tab:2 * tab - x0][:, ::-1]
    return Image.fromarray(a)


def main():
    font = pixel_font(gfxkit.ROOT / "fonts" / "narrow.txt")
    for image, cell, name, rect in PLACES:
        picture = gfxkit.open_cell(image, cell)[0]
        if rect[0] < NARROW_TABS.get(image, 0):  # lp2600.0 keeps its whole tab
            picture = narrow_tab(picture, rect, NARROW_TABS[image])
        gfxkit.save(draw(picture, name, rect, font), "places", image, cell)
    print(f"{len(PLACES)} plates drawn")


if __name__ == "__main__":
    main()
