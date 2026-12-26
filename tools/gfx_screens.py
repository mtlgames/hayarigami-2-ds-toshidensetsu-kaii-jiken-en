"""English for the full-screen backgrounds with headings and labels (group screens): gfx/out/screens/.

    python -X utf8 tools/gfx_screens.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit as kit  # noqa: E402

GROUP = "screens"
TITLE = "OldStandard-Bold.ttf"
WHITE, DARK = (238, 238, 238), (16, 16, 16)


def bright(limit):
    return lambda rgb: rgb.min(2) > limit


def dark(limit):
    return lambda rgb: rgb.max(2) < limit


def strokes(rise=35, floor=90, chroma=60):
    """Thin light lettering: neutral pixels well above what is left once strokes under 5 px are opened away. Photo
    frames and other broad light areas stay."""
    def mask(rgb):
        light = rgb.min(2).astype(np.uint8)
        hat = cv2.morphologyEx(light, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        ink = ((hat > rise) & (light > floor) & (rgb.max(2) - rgb.min(2) < chroma)).astype(np.uint8)
        wide = cv2.dilate(ink, np.ones((5, 5), np.uint8))
        shadow = np.zeros_like(wide)  # the old letters' shadow falls down and to the right
        shadow[2:, 2:] = wide[:-2, :-2]
        return (wide | shadow) > 0
    return mask


# Screens that need only erase + draw. A row: (old lettering rect, English, box, align, style)
LABELS = {
    "bg5557": [
        ((6, 2, 150, 24), "Button Settings", (11, 3, 200, 23), "left", "title"),
        ((34, 141, 222, 159), "Press the button to change.", (30, 141, 226, 159), "center", "panel"),
    ],
    "bg5560": [
        ((6, 2, 120, 24), "Options", (11, 3, 150, 23), "left", "title"),
        ((20, 27, 80, 43), "Sound:", (23, 27, 120, 43), "left", "small"),
        ((45, 47, 160, 63), "Music Volume", (40, 47, 156, 63), "right", "small"),
        ((42, 63, 160, 79), "Effects Volume", (40, 63, 156, 79), "right", "small"),
        ((20, 85, 164, 102), "Skip Unread Text:", (23, 85, 176, 102), "left", "small"),
        ((180, 85, 199, 103), "On", (178, 85, 202, 103), "center", "small"),
        ((215, 86, 234, 103), "Off", (212, 86, 236, 103), "center", "small"),
        ((20, 109, 176, 127), "Auto Play Wait:", (23, 109, 176, 127), "left", "small"),
        ((203, 110, 224, 127), "sec.", (205, 110, 232, 127), "left", "small"),
        ((20, 133, 110, 150), "Button Settings", (23, 133, 150, 150), "left", "small"),
    ],
    "select002": [
        ((141, 28, 207, 42), "Total Read", (120, 27, 204, 42), "right", "small"),
        ((16, 42, 240, 57), "Select a scenario to play.", (10, 41, 246, 56), "center", "small"),
        ((48, 119, 111, 137), "Best Rating", (40, 121, 120, 136), "center", "small"),
        ((57, 138, 106, 156),"Read", (54, 138, 106, 155), "center", "small"),
    ],
    "sukima001": [
        ((138, 3, 190, 20), "Collected", (130, 3, 187, 20), "right", "small"),
        ((15, 18, 240, 34), "Select a scenario to play.", (10, 18, 246, 34), "center", "small"),
    ],
}


EDGES = {
    "bg5557": (((60, 23.5), (178, 23.5), 0),),  # nothing below this line feeds the title's repair
    # the tilted picture frame, each edge fitted to its pixels seen between the old letters (upper left, lower left,
    # lower right), and the straight edge behind the heading (y = 0.614 x - 24.29)
    # (the widths take in the dark strip and the dim second line that run beside each edge)
    # the ladder's rails and rungs, the shelf boards and the edge of the floor behind the labels
    "select002": (((77.3, 116), (82.6, 166), 3), ((18, 134.7), (79, 131.3), 3.2), ((17.5, 151.2), (80.5, 147), 2.2),
                  ((17.5, 153.3), (80.5, 149), 1.6), ((84, 141), (104.5, 137.3), 0), ((101, 115), (117, 128.5), 3.5),
                  ((19, 122.3), (78, 118.6), 0), ((105.8, 131.5), (118, 147), 0), ((48, 133), (48, 118), 0),
                  ((104.5, 134), (117.5, 150.5), 4.5), ((116.5, 36), (116.5, 152), 3),
                  ((25.2, 36), (22, 72), 3), ((66.8, 36), (70, 63), 2.5), ((0, 51), (23, 52), 1.6),
                  ((26, 52.5), (68, 53), 1.6), ((27, 44.2), (66, 45), 1.6), ((26, 57), (82, 57), 0),
                  ((97.5, 50), (97.5, 98), 2), ((82.5, 47), (82.5, 72), 2), ((117.5, 45), (130, 38), 2),
                  ((161.5, 30), (161.5, 62), 2), ((165.8, 30), (165.8, 62), 2.5)),
    "bg5560": (((53, 95.2), (96.6, 75), 9),((53.8, 98.2), (96.9, 135.1), 11), ((102.6, 135.2), (173.9, 94), 11),
               ((39, -0.3), (119, 48.8), 0)),
}
CEILING = {"bg5560": 130}  # no red brighter than this is copied into a filled area: only the frame's edges are


def style(kind):
    if kind == "title":
        return dict(fill=WHITE, edge=DARK, font=TITLE, size=16)
    return dict(fill=WHITE, edge=DARK)


def row_fill(picture, rect, limit, grow=1):
    """Take white lettering off a horizontally striped panel: each inked pixel gets its row's ground colour."""
    x0, y0, x1, y1 = rect
    a = np.array(picture)
    part = a[y0:y1, x0:x1]
    ink = cv2.dilate((part[..., :3].max(2) > limit).astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)) > 0
    for y in range(part.shape[0]):
        clean = np.nonzero(~ink[y])[0]
        for x in np.nonzero(ink[y])[0]:
            part[y, x] = part[y, clean[np.abs(clean - x).argmin()]]
    picture.paste(Image.fromarray(a))


def plain(name, rows):
    picture, _ = kit.open_cell(name)
    for old, _, _, _, kind in rows:
        if kind == "panel":
            row_fill(picture, old, 90)
    original = np.array(picture)
    unletter(picture, [old for old, _, _, _, kind in rows if kind != "panel"], EDGES.get(name, ()), darker=8, ceiling=CEILING.get(name, 255),
             bright_from=80, chroma=45)
    if name == "bg5557":  # the drawing of the DS starts under the title: leave it as it was
        a = np.array(picture)
        a[24:40, 60:178] = original[24:40, 60:178]
        picture.paste(Image.fromarray(a))
    for _, string, box, align, kind in rows:
        kit.text(picture, string, box, align=align, **style(kind))
    kit.save(picture, GROUP, name)


def save_screen():
    picture, _ = kit.open_cell("save001")
    for rect in ((18, 9, 90, 24), (24, 23, 242, 38), (16, 118, 82, 135)):
        row_fill(picture, rect, 70)
    for string, box, align in (("[System]", (22, 10, 100, 24), "left"), ("Total Read", (27, 24, 87, 37), "center"),
                               ("Database", (96, 24, 156, 37), "center"), ("Play Time", (173, 24, 233, 37), "center"),
                               ("Save Point", (20, 119, 100, 134), "left")):
        kit.text(picture, string, box, align=align, fill=WHITE, edge=DARK)
    kit.save(picture, GROUP, "save001")


def splatters():
    """Save / Load / Delete: the keyboard is the same under all three, so each takes its bare background from a
    neighbour where one is clean, keeps its own red splatter and gets new brush lettering."""
    names = ("save002", "save003", "save004")
    words = ("Save", "Load", "Delete")
    originals = {n: np.array(kit.open_cell(n)[0]) for n in names}

    def marks(a):
        r, g, b = (a[..., i].astype(int) for i in range(3))
        red = (r - g > 30) & (r - b > 30)
        white = np.minimum(np.minimum(r, g), b) > 135
        window = np.zeros(r.shape, bool)
        window[0:90, 150:256] = True
        near_red = cv2.dilate((red & window).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        orange = (r > 150) & (g > 35) & (r - b > 30)
        letters = (orange | (white & near_red)) & window
        letters = cv2.dilate(letters.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        return red & (g < 60) & window, letters

    found = {n: marks(originals[n]) for n in names}
    for name, word in zip(names, words):
        a = originals[name].copy()
        red, letters = found[name]
        splat = red & ~letters
        # holes left by the old letters inside the splatter become splatter again
        closed = cv2.morphologyEx(splat.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))) > 0
        rest = letters.copy()
        inside = letters & closed
        a[..., :3][inside] = np.percentile(a[..., :3][splat], 75, axis=0)
        rest &= ~inside
        for other in names:
            if other == name:
                continue
            o_red, o_letters = found[other]
            take = rest & ~o_red & ~o_letters
            a[take] = originals[other][take]
            rest &= ~take
        rgb = cv2.inpaint(a[..., :3].copy(), rest.astype(np.uint8), 3, cv2.INPAINT_TELEA)
        a[..., :3] = rgb
        picture = Image.fromarray(a)
        kit.text(picture, word, (150, 6, 256, 50), font="CaveatBrush.ttf", size=36, fill=(206, 62, 8), edge=WHITE,
                 edge_width=2)
        kit.save(picture, GROUP, name)


def interludes():
    picture, _ = kit.open_cell("sukima002")
    kit.erase(picture, (93, 56, 162, 75), mask=lambda c: (c.min(2) > 175) | (c.max(2) < 85), grow=2)
    kit.erase(picture, (31, 73, 76, 89), mask=dark(90), grow=1)
    kit.text(picture, "Interludes", (80, 56, 176, 75), fill=WHITE, edge=(49, 33, 24), font=TITLE, size=16)
    kit.text(picture, "Subject", (33, 74, 100, 88), align="left", fill=(16, 8, 8))
    kit.save(picture, GROUP, "sukima002")


def database():
    picture, _ = kit.open_cell("ofdb000")
    original = np.array(picture).astype(int)
    ring = original[2:24, 16:240, :3].reshape(-1, 3)
    greens = ring[(ring[:, 1] > ring[:, 0] + 15) & (ring[:, 1] > 50) & (ring[:, 1] < 130)]
    glow = tuple(int(v) for v in np.median(greens, 0)) if len(greens) else (30, 70, 45)
    kit.erase(picture, (14, 1, 242, 23), mask=lambda c: (c.sum(2) > 150), grow=2)
    kit.erase(picture, (129, 25, 180, 43), mask=strokes(), grow=0)
    kit.text(picture, "F.O.A.F. File Database", (10, 2, 246, 23), fill=WHITE, edge=glow, font=TITLE, size=17)
    kit.text(picture, "Collected", (110, 27, 176, 42), align="right", fill=WHITE, edge=DARK)
    kit.save(picture, GROUP, "ofdb000")


STRIPS = (("Episode 0", "Kokuanten"), ("Episode 1", "Precognitive Dream"), ("Episode 2", "Spirit Photo"),
          ("Final Episode", "Hayarigami"), ("Kagome", "Zashiki-warashi"), ("Kogure", "The Elevator Ghost"),
          ("Yuuka", "The Manufactured Urban Legend"), ("Epilogue", "The Domyoji Report"), ("Hitomi", "Revival"),
          ("Interludes",))


def old_letters(picture, rect, bright_from=172, chroma=30):
    """Mask (whole picture) of the lettering in rect: its white strokes, 1 px around them and their shadow, which falls
    2 px down and to the right. Nothing between the strokes beyond that."""
    x0, y0, x1, y1 = rect
    rgb = np.array(picture)[..., :3].astype(int)
    low, span = rgb.min(2), rgb.max(2) - rgb.min(2)
    hat = cv2.morphologyEx(low.astype(np.uint8), cv2.MORPH_TOPHAT,
                           cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    core = np.zeros(low.shape, np.uint8)
    core[y0:y1, x0:x1] = (((low > bright_from) | ((hat > 30) & (low > 115))) & (span < chroma))[y0:y1, x0:x1]
    out = cv2.dilate(core, np.ones((3, 3), np.uint8)) > 0
    for step in (1, 2):
        out[step:, step:] |= core[:-step, :-step] > 0
    return out


def unletter(picture, rect, under=(), darker=10, ceiling=255, **letters):
    """Take the old lettering out of rect. The shadow is soft and uneven, so a first repair over a generous mask says
    how light the ground should be; only the letters and whatever near them is darker than that are then replaced."""
    rects = rect if isinstance(rect, list) else [rect]  # together: one line's letters must not feed another's fill
    core = np.any([old_letters(picture, r, **letters) for r in rects], axis=0).astype(np.uint8)
    wide = cv2.dilate(core, np.ones((7, 7), np.uint8))
    wide[2:, 2:] |= wide[:-2, :-2].copy()
    guess = picture.copy()
    repair(guess, wide > 0, under, ceiling)
    light = lambda im: cv2.blur(np.array(im)[..., :3].astype(np.float32).mean(2), (3, 3))
    now = np.array(picture)[..., :3].astype(np.float32).mean(2)
    shadow = (wide > 0) & (light(guess) - now > darker)
    repair(picture, (core > 0) | shadow, under, ceiling)


def darken(picture, original, rect, area, limit=75):
    """Where the lettering hid nearly all of a dark thing (hair), no neighbour outside says what it was: fill the masked
    pixels of area from the dark pixels that showed between the strokes."""
    core = old_letters(original, rect)
    a, o = np.array(picture), np.array(original)
    shape = np.zeros(core.shape, np.uint8)
    cv2.fillPoly(shape, [np.array(area)], 1)
    inside = shape > 0
    dark_ones = inside & (o[..., :3].astype(int).mean(2) < limit)
    ys, xs = np.nonzero(dark_ones & ~core)
    rng = np.random.default_rng(2)
    for y, x in zip(*np.nonzero(inside & (a[..., :3] != o[..., :3]).any(2))):
        near = np.argsort((xs - x) ** 2 + (ys - y) ** 2)[:4]
        k = rng.choice(near)
        a[y, x] = o[ys[k], xs[k]]
    picture.paste(Image.fromarray(a))


def _crosses(p, q, a, b):
    """Does the way from each of the points q to p cross the segment a-b?"""
    def side(o, d, x):
        return np.sign(d[..., 0] * (x[..., 1] - o[..., 1]) - d[..., 1] * (x[..., 0] - o[..., 0]))
    return (side(a, b - a, q) * side(a, b - a, p) < 0) & (side(q, p - q, a) * side(q, p - q, b) < 0)


def repair(picture, mask, lines=(), ceiling=255):
    """Fill mask from the picture around it. lines: ((x0, y0), (x1, y1), width) of straight things that run under the
    lettering, in pixel coordinates. A line with a width is drawn on through in its own colours; then each side is
    filled from its own nearest pixels (width 0: only an edge between two areas, nothing drawn)."""
    a = np.array(picture)
    source = a[..., :3].copy()
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    points = np.stack([xs, ys], 2).astype(float)
    opaque = a[..., 3] > 0
    todo = mask & opaque
    band = np.zeros(mask.shape, bool)
    rng = np.random.default_rng(1)
    # broad bands (an edge with what runs beside it) meet at corners: there a pixel belongs to the nearest edge
    away = np.full((len(lines), *mask.shape), np.inf)
    for i, (start, end, width) in enumerate(lines):
        if width > 6:
            start, way = np.array(start, float), np.subtract(end, start).astype(float)
            length = np.linalg.norm(way)
            t = (points - start) @ (way / length)
            off = np.abs((points - start) @ (np.array([-way[1], way[0]]) / length))
            away[i] = np.where((off <= width / 2) & (t >= 0) & (t <= length), off, np.inf)
    owner = np.where(np.isfinite(away).any(0), away.argmin(0), -1) if len(lines) else None
    for i, (start, end, width) in enumerate(lines):
        if not width:
            continue
        start, end = np.array(start, float), np.array(end, float)
        length = np.linalg.norm(end - start)
        along = (end - start) / length
        t = (points - start) @ along
        off = (points - start) @ np.array([-along[1], along[0]])
        on = (np.abs(off) <= width / 2) & (t >= 0) & (t <= length)
        known = (np.abs(off) <= width / 2 + 0.6) & ~mask & opaque & (t >= -12) & (t <= length + 12)
        if width > 6:
            on &= owner == i
            known &= (owner == i) | (owner == -1)
        kt, ko, colours = t[known], off[known], source[known].astype(float)
        for y, x in zip(*np.nonzero(on & todo & ~band)):
            same = np.abs(ko - off[y, x]) <= 0.6
            ends = []
            for half in (same & (kt < t[y, x]), same & (kt >= t[y, x])):
                if half.any():
                    near = np.nonzero(half)[0][np.argsort(np.abs(kt[half] - t[y, x]))[:2]]
                    ends.append((abs(kt[near[0]] - t[y, x]) + 0.5, colours[near].mean(0)))
            if ends:
                weight = np.array([1 / d for d, _ in ends])
                a[y, x, :3] = (weight[:, None] * np.array([c for _, c in ends])).sum(0) / weight.sum()
                band[y, x] = True
        band |= on
    close_by = cv2.dilate(todo.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0  # farther pixels never win
    known = ~mask & ~band & opaque & close_by & (source[..., 0] <= ceiling)
    spots, colours = points[known], source[known]
    for y, x in zip(*np.nonzero(todo & ~band)):
        p = points[y, x]
        far = ((spots - p) ** 2).sum(1)
        near = np.argsort(far)[:400]
        seen = np.ones(len(near), bool)
        for start, end, _ in lines:
            seen &= ~_crosses(p, spots[near], np.array(start, float), np.array(end, float))
        near = near[seen][:4] if seen.any() else near[:4]
        weight = 1 / far[near] ** 1.5
        # one of the neighbours, not their mean: the grain of paper and photo stays
        a[y, x, :3] = colours[rng.choice(near, p=weight / weight.sum())]
    picture.paste(Image.fromarray(a))


# select001: per strip the old line's rect, then what runs under it (see repair)
UNDER = (
    ((45, 14, 143, 27), (((8, 13.6), (110, 20), 2.5), ((109.5, 20), (109.5, 36), 2.5), ((20, 21.5), (68, 26), 0),
((111, 20.5), (145, 24.5), 0))),
    ((47, 14, 146, 27), (((41, 19), (46.5, 36), 2.5), ((111, 7), (117, 36), 2.5), ((143, 17), (188, 22.5), 2.5),
                         ((55, 14.5), (110, 7), 2.5), ((40, 10), (58, 15), 2),
                         ((147.5, 17), (144, 36), 3))),
    ((39, 14, 152, 27), (((8, 13), (54, 13), 2.5), ((52.5, 12), (52.5, 36), 3.5), ((10, 15), (51, 15), 0),
                         ((115, 8), (93.5, 36), 2.5), ((118, 8), (156, 36), 2.5))),
    ((39, 14, 152, 27), (((13, 12), (112, 11.5), 2.5), ((70, 35.5), (132, 6.7), 2.5), ((134, 8), (148, 36), 2.5),
                         ((143, 18.5), (186, 25), 2.5))),
    ((28, 14, 168, 27), (((68, 20.3), (170, 20.3), 2), ((67.5, 21), (67.5, 36), 2.5), ((169.5, 20), (169.5, 36), 2.5),
                         ((40, 9.5), (114, 14), 2.5))),
    ((12, 14, 187, 27), (((85.5, 7), (83, 36), 2.5), ((86, 8), (188, 16), 2.5), ((187.5, 16), (184.5, 36), 2.5),
                         ((103, 12), (103, 36), 3), ((109.5, 12), (109.5, 36), 0), ((133, 16), (133, 36), 2.5))),
    ((6, 14, 195, 27), (((5, 14), (48, 12), 2.5), ((8, 15.3), (49, 14.5), 0), ((11, 27), (47, 27), 0),
                        ((8.5, 13), (7, 36), 3), ((50.5, 11), (51.5, 36), 3.5),
                        ((88.5, 7), (83, 36), 2.5), ((90, 6.5), (189, 23), 2.5),((189.5, 22), (186, 36), 2.5))),
    ((28, 14, 170, 27), (((10, 11), (60, 13.5), 2.5), ((55.5, 12), (52.5, 36), 3), ((66, 13.5), (90, 6.5), 2.5),
                         ((91, 8), (99.5, 36), 3), ((64.5, 9), (68.5, 27), 1.2),
((119, 35.5), (159, 6.5), 3), ((161, 8), (185, 36), 3))),
    ((43, 14, 156, 27), (((22, 8), (58, 16), 2), ((58, 15.5), (106, 27), 2), ((103, 36), (110.5, 22), 2.5), ((148, 9), (144.5, 36), 2.5))),
    ((70, 14, 131, 28), (((27, 7), (80, 21), 2), ((64, 23.5), (108, 21.5), 2.5), ((65, 23), (68, 36), 2.5),
                         ((107, 21), (112, 36), 2.5))),
)


def repaired(cell, picture):
    """A strip with the old line gone."""
    original = picture.copy()
    rect, under = UNDER[cell]
    unletter(picture, rect, under)
    if cell == 6:  # the hair above the forehead of the left photo
        darken(picture, original, rect,
               ((11, 15), (48, 15), (48, 29), (41, 26), (35, 23), (30, 24), (23, 23), (16, 25), (11, 29)))
    if cell == 7:  # the two heads of hair on the left
        darken(picture, original, rect, ((31, 17), (50, 16), (50, 30), (43, 29), (37, 27), (31, 26)))
        darken(picture, original, rect, ((57, 15), (71, 14), (71, 21), (57, 23)), limit=90)


def strips():
    for cell, lines in enumerate(STRIPS):
        picture, _ = kit.open_cell("select001", cell)
        rect, under = UNDER[cell]
        repaired(cell, picture)
        kit.text(picture, "\n".join(lines), (0, 10, 200, 43), fill=WHITE, edge=DARK, font=TITLE,
                 size=16 if len(lines) == 1 else 13, leading=16)
        kit.save(picture, GROUP, "select001", cell)


def sound_archive():
    small, _ = kit.open_cell("otomono000", 14)
    kit.erase(small, (0, 0, 56, 16), clear=True)
    kit.text(small, "Collected", (0, 0, 48, 16), fill=(230, 222, 222), edge=(49, 49, 49))
    kit.save(small, GROUP, "otomono000", 14)
    # cell 15 shows the same label tiles 60 px to the right
    whole, _ = kit.open_cell("otomono000", 15)
    whole.paste(small.crop((0, 0, 48, 16)), (60, 0))
    kit.save(whole, GROUP, "otomono000", 15)


if __name__ == "__main__":
    for name, rows in LABELS.items():
        plain(name, rows)
    save_screen()
    splatters()
    interludes()
    database()
    strips()
    sound_archive()
