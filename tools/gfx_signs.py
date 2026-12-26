#!/usr/bin/env python3
"""Draw the signs that stand in the scenery (door plaque, hospital canopy, gate, gravestone, bus stop, theatre front).

    python -X utf8 tools/gfx_signs.py [NAME ..]

Several pictures are one place at different hours, so the ink is always taken from the old lettering itself. Marks no
player can read (ward arrows, notices on a board, the timetable) stay."""
import functools
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402
from gfx_writings import grown, heal, polygon  # noqa: E402

GROUP = "signs"
# capitals of 5 rows, for the round bus stop sign
TINY = {"K": ["#.#", "#.#", "##.", "#.#", "#.#"], "O": ["###", "#.#", "#.#", "#.#", "###"],
        "U": ["#.#", "#.#", "#.#", "#.#", "###"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
        "A": [".#.", "#.#", "###", "#.#", "#.#"], "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
        "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"]}


def cell(name, number=0):
    return np.array(gfxkit.open_cell(name, number)[0]).astype(int)


def save(a, name, number=0):
    gfxkit.save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), GROUP, name, number)


def glyphs(string, font):
    """(x, mask) of each letter of a line; capitals start at the top row."""
    out, at = [], 0
    for char in string:
        if char == " ":
            at += 3 if font == "latin" else 2
            continue
        g = np.array([[c == "#" for c in row] for row in TINY[char]]) if font == "tiny" \
            else np.array(gfxkit.mask_of(char, font)) > 0
        out.append((at, g))
        at += g.shape[1] + 1
    return out


def wide(string, font):
    at, g = glyphs(string, font)[-1]
    return at + g.shape[1]


def line(size, string, x, y, font="narrow", slope=0.0, down=False):
    """Mask of a line whose first capital has its top left at (x, y): upright letters stepping along the slope, or,
    with down, the whole line turned to read from top to bottom, x then being the left side of its descenders."""
    out = np.zeros(size, bool)
    for at, g in glyphs(string, font):
        if down:
            g = np.rot90(g, -1)
            left, top = x + (9 - g.shape[1]), y + at
        else:
            left, top = x + at, y + round(at * slope)
        part = out[top:top + g.shape[0], left:left + g.shape[1]]
        part |= g[:part.shape[0], :part.shape[1]]
    return out


def inside(a, rect):
    out = np.zeros(a.shape[:2], bool)
    out[rect[1]:rect[3], rect[0]:rect[2]] = True
    return out


def grey(a):
    return a[..., :3].sum(2) / 3


def ink(a, mask, share):
    """Mean colour of the darkest (share < 0) or lightest part of the masked pixels."""
    spots = a[mask][:, :3]
    order = np.argsort(spots.sum(1))
    count = max(1, int(len(order) * abs(share)))
    return spots[order[:count] if share < 0 else order[-count:]].mean(0)


def paint(a, mask, colour, alpha=1.0):
    a[mask, :3] = np.round(a[mask, :3] * (1 - alpha) + np.array(colour) * alpha)


def flat(a, area, clean):
    """Fill the area with the face's own colour, a plane through its clean pixels, and their grain."""
    ys, xs = np.nonzero(clean)
    base = np.stack([xs, ys, np.ones(len(xs))], 1)
    plane = np.linalg.lstsq(base, a[ys, xs, :3], rcond=None)[0]
    rest = a[ys, xs, :3] - base @ plane
    ys, xs = np.nonzero(area)
    pick = np.random.default_rng(1).integers(0, len(rest), len(ys))
    a[ys, xs, :3] = np.clip(np.round(np.stack([xs, ys, np.ones(len(xs))], 1) @ plane + rest[pick]), 0, 255)


# ---- the archive's door -------------------------------------------------------------------------------------------
def plaque(name):
    a = cell(name, 1)
    board = inside(a, (161, 76, 227, 86))
    strokes = board & (grey(a) < np.median(grey(a)[board]) - 4)
    black = ink(a, strokes, -0.3)
    flat(a, inside(a, (162, 75, 226, 87)), board & ~grown(strokes))
    x0, x1, top, low, more = 154, 234, 70, 92, 8  # the plaque with a rim of door, made taller for two lines
    tall = cv2.resize(a[top:low, x0:x1, :3].astype(np.uint8), (x1 - x0, low - top + more), interpolation=cv2.INTER_LINEAR)
    a[top - more // 2:low + more // 2, x0:x1, :3] = tall
    for string, y in (("Police History", 72), ("Compilation Office", 81)):
        paint(a, line(a.shape[:2], string, 194 - wide(string, "narrow") // 2, y, slope=0.014), black)
    save(a, name, 1)


# ---- the hospital -------------------------------------------------------------------------------------------------
# picture: how far its canopy stands from the one in bg0125
CANOPY = {"bg0125": (0, 0), "bg0126": (1, -7), "bg0127": (0, 0)}


def canopy(name):
    a = cell(name)
    size = a.shape[:2]
    dx, dy = CANOPY[name]

    def region(*corners):
        return polygon(size, [(x + dx, y + dy) for x, y in corners])

    letters = region((5, 89.5), (75, 69), (75, 90), (5, 102)) > 0.5  # the canopy's side, left of its clean end
    light, dark = ink(a, letters, 0.12), ink(a, letters, -0.12)
    level = grey(a)
    clean = region((76, 71), (87, 68), (87, 86), (76, 88)) > 0.99
    middle = np.median(level[clean])
    flat(a, letters, clean | letters & (abs(level - middle) < 5))
    for string, x, y, slope in (("Kamone University", 7, 90, -0.27), ("Hospital", 32, 92, -0.22)):
        for shift, colour in ((1, dark), (0, light)):
            paint(a, line(size, string, x + dx + shift, y + dy + shift, slope=slope), colour)
    save(a, name)


WARD = {"bg0130": (222, 61, 220), "bg0131": (234, 60, 234), "bg0132": (234, 60, 234)}  # text x, y; board from x


def ward(name):
    a = cell(name)
    x, y, x0 = WARD[name]
    board = inside(a, (x0, y + 1, min(256, x0 + 26), y + 8))
    strokes = board & (grey(a) < np.median(grey(a)[board]) - (12 if name == "bg0130" else 5))
    black = ink(a, strokes, -0.4)
    flat(a, board, board & ~grown(strokes))
    paint(a, line(a.shape[:2], "Wing 2", x, y, slope=-0.04), black)
    save(a, name)


# ---- the university's gate ----------------------------------------------------------------------------------------
def gate(name):
    a = cell(name)
    x0, x1, top, low, more = 85, 98, 58, 118, 7
    face = inside(a, (x0 + 1, top + 1, x1 - 1, low - 2))
    strokes = face & (grey(a) > np.median(grey(a)[face]) + 8)
    light = ink(a, strokes, 0.04)
    flat(a, inside(a, (x0 + 1, top + 1, x1 - 2, low - 2)), face & (grey(a) < np.median(grey(a)[face])))
    a[low - 3 + more:low + more, x0:x1] = a[low - 3:low, x0:x1]  # the plaque's foot, lower: the name needs the length
    a[low - 3:low - 3 + more, x0:x1] = a[low - 3 - more:low - 3, x0:x1]
    paint(a, line(a.shape[:2], "Sumino University", x0 + 1, top + 3, down=True), light)
    save(a, name)


# ---- the grave ----------------------------------------------------------------------------------------------------
def grave(name):
    a = cell(name)
    face = inside(a, (210, 67, 225, 145))
    strokes = face & (grey(a) < np.median(grey(a)[face]) - 12)
    black = ink(a, strokes, -0.15)
    flat(a, inside(a, (211, 67, 223, 145)), face & ~grown(strokes))
    paint(a, line(a.shape[:2], "Soga Family Grave", 213, 75, down=True), black)
    save(a, name)


# ---- the bus stop -------------------------------------------------------------------------------------------------
def bus_stop(name):
    a = cell(name)
    band = inside(a, (189, 43, 213, 51))
    strokes = band & (grey(a) < np.median(grey(a)[band]) - 8)
    black = ink(a, strokes, -0.4)
    heal(a, grown(strokes) & band, 3)
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    disc = (xs - 200.5) ** 2 + (ys - 46.3) ** 2 < 12.6 ** 2
    taller = disc & (ys >= 40) & (ys < 54)  # the light band, high enough for two lines
    flat(a, taller, band & ~grown(strokes))
    for string, y in (("KOKURA", 41), ("YAMA", 47)):
        paint(a, line(a.shape[:2], string, 201 - (wide(string, "tiny") + 1) // 2, y, "tiny"), black)
    save(a, name)


# ---- the theatre --------------------------------------------------------------------------------------------------
def theatre(name):
    a = cell(name)
    size = a.shape[:2]
    area = polygon(size, [(105, 63), (171, 73), (171, 91.4), (105, 81.8)]) > 0.5
    level = grey(a)
    strokes = area & (abs(level - np.median(level[area])) > (8 if name == "bg1302" else 14))
    light, dark = ink(a, strokes, 0.25), ink(a, strokes, -0.2)
    under = polygon(size, [(0, 66), (255, 103), (255, 191), (0, 191)]) > 0.05  # the eave: nothing of it may spread up
    a[under, 3] = 0
    heal(a, grown(strokes, 2) & area, 4)
    a[..., 3] = 255
    string = "Sennenki Theater Company"
    x = 139 - wide(string, "latin") // 2
    y = round(68 + (x - 107) * 0.155)
    for shift, colour in ((1, dark), (0, light)):
        paint(a, line(size, string, x + shift, y + shift, "latin", 0.155), colour)
    save(a, name)


# ---- the barrier --------------------------------------------------------------------------------------------------
def barrier(name):
    a = cell(name)
    size = a.shape[:2]
    area = polygon(size, [(63, 111), (133, 95), (133, 108), (63, 125)]) > 0.5
    cross = inside(a, (93, 104, 105, 116))
    strokes = area & ~cross & (a[..., 2] > 85)
    light = ink(a, strokes, 0.4)
    heal(a, grown(strokes) & ~cross, 4)
    for string, x in (("SAFETY", 91 - wide("SAFETY", "latin")), ("FIRST", 107)):
        paint(a, line(size, string, x, round(106 + (98 - x) * 0.246), "latin", -0.246), light, 0.95)
    save(a, name)


# ---- the video recorder's blue screen -------------------------------------------------------------------------------
def video(name):
    a = cell(name, 11)
    area = inside(a, (16, 16, 64, 32))  # the only tiles of its own; the rest is one blue tile over and over
    white = a[area & (a[..., 0] > 128)][0, :3]
    a[area] = a[2, 2]
    for n, (at, g) in enumerate(glyphs("Video 1", "latin")):  # twice as high, strokes 2 px each way
        g = np.repeat(np.pad(g[:8], ((0, 0), (0, 1))), 2, 0)
        g[:, 1:] |= g[:, :-1].copy()
        a[16:32, 18 + at + n:18 + at + n + g.shape[1], :3][g] = white
    save(a, name, 11)


DRAW = {"bg0105": plaque, **dict.fromkeys(CANOPY, canopy), **dict.fromkeys(WARD, ward), "bg0240": gate, "bg0241": gate,
        "bg1255": grave, "bg0300": bus_stop, "bg1300": theatre, "bg1301": theatre, "bg1302": theatre,
        "bg1740": barrier, "anime0701": video}
DRAW = {name: functools.partial(how, name) for name, how in DRAW.items()}


def main():
    for name in sys.argv[1:] or DRAW:
        DRAW[name]()


if __name__ == "__main__":
    main()
