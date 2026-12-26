"""English lettering for the cards, maps, signs, covers and boxes in scene pictures -> gfx/out/props/.

    python -X utf8 tools/gfx_props.py [NAME ..]

Only the strokes of the old lettering are masked and filled (the rest of the thing stays as drawn); English on a
tilted thing follows its tilt. Print that nobody could read in the original becomes short Latin-looking strokes.
"""
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

S = 4  # lettering is drawn at this scale, turned, then scaled down
BOLD, BRUSH = "OldStandard-Bold.ttf", "CaveatBrush.ttf"


# ---------------------------------------------------------------- taking the old lettering out

def _region(shape, area):
    """Booleans of a rect (x0, y0, x1, y1) or a polygon [(x, y), ..]."""
    m = np.zeros(shape, np.uint8)
    if isinstance(area, tuple):
        x0, y0, x1, y1 = area
        m[y0:y1, x0:x1] = 1
    else:
        cv2.fillPoly(m, [np.array(area, np.int32)], 1)
    return m.astype(bool)


def ink(picture, area, kind="dark", t=30, k=7):
    """Mask of the strokes in area: pixels darker ("dark"), lighter ("light") or either ("both") than the material
    around them by more than t; or a function of the whole RGB int array."""
    rgb = np.array(picture)[..., :3]
    if callable(kind):
        m = kind(rgb.astype(int))
    else:
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        box = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
        dark = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, box).astype(int) - gray > t
        light = gray.astype(int) - cv2.morphologyEx(gray, cv2.MORPH_OPEN, box) > t
        m = {"dark": dark, "light": light, "both": dark | light}[kind]
    return m & _region(rgb.shape[:2], area)


def wipe(picture, area, kind="dark", t=30, k=7, grow=1, radius=2):
    """Inpaint the strokes (grown by at most one pixel, never outside area)."""
    m = ink(picture, area, kind, t, k)
    if grow:
        m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & _region(m.shape, area)
    a = np.array(picture)
    solid = a[..., 3] >= 128  # what is see-through has no colour to carry into the gaps: fill it too, then drop it
    filled = cv2.inpaint(a[..., :3].copy(), (m | ~solid).astype(np.uint8), radius, cv2.INPAINT_TELEA)
    a[..., :3] = np.where((m & solid)[..., None], filled, a[..., :3])
    picture.paste(Image.fromarray(a))


def colfill(picture, rect, kind, rows, t=20, k=9, seed=1):
    """For an upright book spine: each stroke pixel takes its own column's colour from the clean rows (y0, y1), so
    the spine's edges and shading run straight through where the lettering was."""
    m = ink(picture, rect, kind, t, k)
    m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & _region(m.shape, rect)
    a = np.array(picture)
    old = a.copy()
    rng = random.Random(seed)
    for y, x in zip(*np.nonzero(m)):
        a[y, x] = old[rng.randrange(*rows), x]
    picture.paste(Image.fromarray(a))


def rowfill(picture, rect,kind="dark", t=12, k=9, seed=1):
    """For a ruled table under a band of light: fill each stroke pixel with a clean pixel of the same row of the same
    box, so the band and the grain run through and the rules around the box are not drawn into it."""
    x0, y0, x1, y1 = rect
    m = ink(picture, rect, kind, t, k)
    m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & _region(m.shape, rect)
    a = np.array(picture)
    old = a.copy()
    rng = random.Random(seed)
    for y in range(y0, y1):
        clean = [x for x in range(x0, x1) if not m[y, x]]
        if len(clean) < 3:  # a row the letters cover whole: take the darker half of the row
            row = sorted(range(x0, x1), key=lambda x: -int(old[y, x, :3].sum()))
            clean = row[:max(3, len(row) // 4)]
        for x in range(x0, x1):
            if m[y, x]:
                near = sorted(clean, key=lambda c: abs(c - x))[:8]
                a[y, x] = old[y, rng.choice(near)]
    picture.paste(Image.fromarray(a))


# ---------------------------------------------------------------- lettering

def surface(picture, area, clean, degree=2, grain=1.5, seed=1):
    """Repaint a panel (booleans) with its own colour or gradient: a smooth fit through the pixels of it that
    `clean` accepts (a function of the int RGB array), lettering thrown out as what the fit cannot follow."""
    a = np.array(picture)
    rgb = a[..., :3].astype(float)
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] / 100
    terms = np.stack([x ** i * y ** (n - i) for n in range(degree + 1) for i in range(n + 1)], -1)
    use = area & clean(a[..., :3].astype(int))
    for _ in range(4):
        k = np.linalg.lstsq(terms[use], rgb[use], rcond=None)[0]
        miss = np.abs(terms @ k - rgb).sum(2)
        use = area & clean(a[..., :3].astype(int)) & (miss < max(18, np.percentile(miss[use], 80)))
    fill = terms @ k + np.random.default_rng(seed).normal(0, grain, (*a.shape[:2], 1))
    a[area, :3] = np.clip(fill, 0, 255).round().astype(np.uint8)[area]
    picture.paste(Image.fromarray(a))


def smooth(picture, points, colour):
    """A filled polygon with soft edges."""
    a = np.array(picture)
    m = np.zeros((a.shape[0] * S, a.shape[1] * S), np.uint8)
    cv2.fillPoly(m, [(np.array(points, float) * S).round().astype(np.int32)], 255)
    c = (cv2.resize(m, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA) / 255)[..., None]
    a[..., :3] = (a[..., :3] * (1 - c) + np.array(colour, float) * c).round().astype(np.uint8)
    picture.paste(Image.fromarray(a))


# ---------------------------------------------------------------- lettering

def _mask(string, font, size):
    if font in gfxkit.SHEETS:
        m = Image.fromarray(_pixels(string, font).astype(np.uint8) * 255)
        return np.array(m.resize((m.width * S, m.height * S), Image.NEAREST)), 7 if font == "narrow" else 8
    m = gfxkit.mask_of(string, font, size * S)
    return np.array(m), gfxkit.mask_of("H", font, size * S).height / S


def _turned(shape, string, centre, font, size, angle, width, lean, stretch, long=1.0):
    """The line's coverage (0..1) on the picture: capitals centred on `centre`, baseline at `angle` degrees
    (clockwise), upright strokes at `lean` degrees from the baseline's normal, squeezed to `width` if wider."""
    m, cap = _mask(string, font, size)
    wide = m.shape[1] / S
    sx = min(1.0, width / wide) if width else 1.0
    a, b = math.radians(angle), math.radians(angle + 90 + lean)
    u = np.array([math.cos(a), math.sin(a)]) * sx * long
    v = np.array([math.cos(b), math.sin(b)]) * stretch
    origin = np.array(centre, float) * S - u * m.shape[1] / 2 - v * cap * S / 2
    matrix = np.float32([[u[0], v[0], origin[0]], [u[1], v[1], origin[1]]])
    big = cv2.warpAffine(m, matrix, (shape[1] * S, shape[0] * S), flags=cv2.INTER_LINEAR)
    return big


def put(picture, string, centre, colour, font="narrow", size=0, angle=0, width=0, lean=0, stretch=1.0, edge=None,
        gain=1.5, strength=1.0, lower=None, long=1.0):
    """Letter one line. edge: outline colour, 1 px. lower: (y, colour) for the part of the line below y."""
    a = np.array(picture)
    big = _turned(a.shape[:2], string, centre, font, size, angle, width, lean, stretch, long)
    size_ = (a.shape[1], a.shape[0])

    def cover(layer):
        c = cv2.resize(layer, size_, interpolation=cv2.INTER_AREA).astype(float) / 255
        return np.clip((c - 0.5) * gain + 0.5, 0, 1)[..., None]

    rgb = a[..., :3].astype(float)
    solid = (a[..., 3] >= 128)[..., None]
    if edge is not None:
        round_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * S + 1, 2 * S + 1))
        e = cover(cv2.dilate(big, round_)) * solid
        rgb = rgb * (1 - e) + np.array(edge, float) * e
    c = cover(big) * solid * strength
    fill = np.zeros_like(rgb) + np.array(colour, float)
    if lower:
        fill[lower[0]:] = lower[1]
    rgb = rgb * (1 - c) + fill * c
    a[..., :3] = rgb.round().astype(np.uint8)
    picture.paste(Image.fromarray(a))


EXTRA = {"!": ["#", "#", "#", "#", "#", ".", "#", ".", "."],
         ",": ["..", "..", "..", "..", "..", ".#", ".#", "#.", ".."],
         "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."]}


def _pixels(string, font):
    """One line in a pixel font as booleans; the narrow font's few missing signs are drawn here."""
    if font != "narrow":
        return np.array(gfxkit.mask_of(string, font)) > 127
    glyphs = gfxkit._pixel_font("narrow")
    parts = []
    for char in string:
        if char == " ":
            parts.append(np.zeros((9, 2), bool))
        else:
            g = np.array([[c == "#" for c in row] for row in EXTRA[char]]) if char in EXTRA else glyphs[char]
            parts += [g, np.zeros((9, 1), bool)]
    return np.hstack(parts[:-1] if string[-1] != " " else parts)


def upright(picture, string, centre, colour, angle, edge=None, font="narrow", scale=1):
    """Crisp pixel lettering reading downward (angle near 90 degrees, clockwise): turned a quarter, then every row
    slid sideways to follow the lean."""
    m = np.rot90(_pixels(string, font), -1)  # capitals are now the rightmost columns
    across, along = scale if isinstance(scale, tuple) else (scale, scale)
    m = cv2.resize(m.astype(np.uint8), None, fx=across, fy=along, interpolation=cv2.INTER_NEAREST).astype(bool)
    cap = round((7 if font == "narrow" else 8) * across)
    high, wide = m.shape
    drift = math.cos(math.radians(angle)) / math.sin(math.radians(angle))
    mask = np.zeros((picture.height, picture.width), bool)
    y0 = round(centre[1] - high / 2)
    for y in range(high):
        left = round(centre[0] + drift * (y - high / 2) + cap / 2) - wide
        for x in range(wide):
            if m[y, x] and 0 <= y0 + y < picture.height and 0 <= left + x < picture.width:
                mask[y0 + y, left + x] = True
    _stamp(picture, mask, colour, edge)


def _stamp(picture, mask, colour, edge):
    a = np.array(picture)
    solid = a[..., 3] >= 128
    if edge is not None:
        ring = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~mask & solid
        a[ring, :3] = edge
    a[mask & solid, :3] = colour
    picture.paste(Image.fromarray(a))


def tilted(picture, string, centre, colour, slope=0.0, edge=None, font="narrow"):
    """Crisp pixel lettering on a gently tilted line: every column moves down by slope per pixel."""
    m = _pixels(string, font)
    cap = 7 if font == "narrow" else 8
    high, wide = m.shape
    mask = np.zeros((picture.height, picture.width), bool)
    x0 = round(centre[0] - wide / 2)
    for x in range(wide):
        top = round(centre[1] - cap / 2 + slope * (x - wide / 2))
        for y in range(high):
            if m[y, x] and 0 <= top + y < picture.height and 0 <= x0 + x < picture.width:
                mask[top + y, x0 + x] = True
    _stamp(picture, mask, colour, edge)


def scrawl(picture, centre, length, colour, angle=0, high=3, strength=0.75, seed=0):
    """A line of print too small to read: little Latin-like upright strokes and bowls in words."""
    rng = random.Random(seed * 977 + int(length))
    n = int(length)
    m = np.zeros((high + 2, n + 2), np.uint8)
    x = 0
    while x < n:
        for _ in range(rng.randint(2, 6)):
            if x >= n - 1:
                break
            tall = high + 1 if rng.random() < 0.25 else high - 1
            m[high + 1 - tall:high + 1, x] = 255
            m[high + 1 - rng.choice((1, tall)), x:x + 2] = 255
            x += rng.choice((2, 2, 3))
        x += 2
    big = cv2.resize(m, (m.shape[1] * S, m.shape[0] * S), interpolation=cv2.INTER_NEAREST)
    a = np.array(picture)
    r = math.radians(angle)
    u, v = np.array([math.cos(r), math.sin(r)]), np.array([-math.sin(r), math.cos(r)])
    origin = np.array(centre, float) * S - u * big.shape[1] / 2 - v * big.shape[0] / 2
    matrix = np.float32([[u[0], v[0], origin[0]], [u[1], v[1], origin[1]]])
    big = cv2.warpAffine(big, matrix, (a.shape[1] * S, a.shape[0] * S))
    c = cv2.resize(big, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA).astype(float) / 255
    c = (np.clip(c * 1.3, 0, 1) * strength * (a[..., 3] >= 128))[..., None]
    a[..., :3] = (a[..., :3] * (1 - c) + np.array(colour, float) * c).round().astype(np.uint8)
    picture.paste(Image.fromarray(a))


# ---------------------------------------------------------------- cards

def ci2210(p):
    wipe(p, [(90, 71), (119, 65), (121, 76), (95, 82)], t=14, k=9)    # 夢占い師
    wipe(p, [(121, 62), (163, 53), (168, 69), (127, 77)], t=14, k=11)  # 宮本舞
    wipe(p, [(118, 87), (167, 76), (169, 81), (121, 93)], t=14, k=5)
    wipe(p, [(136, 92), (175, 83), (177, 88), (138, 98)], t=10, k=5)
    wipe(p, [(138, 97), (185, 88), (187, 93), (141, 103)], t=8, k=5)
    tilted(p, "Dream Diviner", (100, 74.5), (40, 40, 40), slope=-0.18)
    tilted(p, "Mai Miyamoto", (153, 63.5), (20, 20, 20), slope=-0.18)
    scrawl(p, (143, 84), 46, (60, 60, 60), angle=-11, seed=1)
    scrawl(p, (156, 90), 32, (50, 50, 50), angle=-11, seed=2)
    scrawl(p, (162, 96), 40, (20, 20, 20), angle=-11, seed=3)


def ci2245(p):
    wipe(p, [(89, 26), (133, 38), (130, 50), (87, 37)], t=18, k=9)     # 都議会議員
    wipe(p, [(115, 57), (166, 69), (162, 84), (111, 71)], t=25, k=11)  # 宮本篤
    wipe(p, [(131, 84), (189, 99), (187, 104), (129, 90)], t=12, k=5)
    wipe(p, [(146, 93), (184, 102), (182, 108), (144, 99)], t=10, k=5)
    tilted(p, "Metropolitan", (116, 34.5), (25, 25, 25), slope=0.25)
    tilted(p, "Assemblyman", (114, 44), (25, 25, 25), slope=0.25)
    put(p, "Atsushi Miyamoto", (138, 70), (15, 15, 15), font=BOLD, size=10, angle=13.5, width=88, gain=1.7)
    scrawl(p, (159, 93), 56, (55, 55, 55), angle=14, seed=4)
    scrawl(p, (165, 101), 36, (55, 55, 55), angle=14, seed=5)


def ci2615(p):
    wipe(p, [(23, 19), (73, 26), (72, 36), (22, 30)], t=25, k=9)    # 東東スポーツ (the rule under it stays)
    wipe(p, [(38, 53), (62, 55), (61, 71), (37, 68)], t=22, k=7)    # 編集部 記者
    wipe(p, [(62, 55), (107, 59), (106, 75), (61, 70)], t=22, k=9)  # reading and name
    wipe(p, [(37, 77), (93, 83), (92, 89), (36, 83)], t=18, k=5)    # address
    wipe(p, [(97, 83), (119, 85), (119, 94), (97, 91)], t=18, k=5)  # subscriptions
    wipe(p, [(31, 89), (47, 91), (46, 97), (31, 95)], t=12, k=9)    # 携帯
    tilted(p, "Toto Sports", (48, 27.5), (10, 10, 10), slope=0.12)
    tilted(p, "Editorial", (48, 58.5), (60, 60, 60), slope=0.1)
    tilted(p, "Reporter", (47, 67.5), (60, 60, 60), slope=0.1)
    tilted(p, "Keizo Ochiai", (91, 66), (15, 15, 15), slope=0.1)
    scrawl(p, (65, 83), 54, (45, 45, 45), angle=6, seed=6)
    scrawl(p, (109, 88), 19, (40, 40, 40), angle=6, seed=7)
    tilted(p, "Cell", (39, 95), (60, 60, 60), slope=0.1)


def ci2881(p):
    paper = _region((p.height, p.width), [(46, 53), (79, 59), (76, 84), (42, 78)])  # inside the blue frame
    surface(p, paper, lambda c: (c.sum(2) > 390) & (c[..., 2] - c[..., 0] < 40))
    navy = (22, 24, 40)
    tilted(p, "Officer", (61, 58), navy)
    tilted(p, "Soichiro", (60, 66.5), navy)
    tilted(p, "Kogure", (59, 75), navy)
    rowfill(p, (27, 171, 49, 176), lambda c: c.sum(2) < 480)  # 警視庁: only the glyphs, the ribbon stays
    wipe(p, [(49, 171), (56, 173), (56, 180), (49, 178)], t=15, k=9)  # its last sign, at the fold
    tilted(p, "TOKYO", (38, 173.5), (70, 46, 14))


# ---------------------------------------------------------------- the staff list

PEOPLE = ["Takafumi Oki", "Sei Maekawa", "Kazushi Nogami", "Yoshiki Miyaoka", "Yuta Wada", "Hinako Misono",
          "Tokuhiro Hasegawa", "Takumi Manabe"]
PRINT = (6, 4, 4)


def _move_rule(p, rows):
    """The address column is too narrow for its English: move the rule before it 9 px to the left."""
    a = np.array(p)
    rule = a[rows[0]:rows[1], 233:237].copy()
    part = a[rows[0]:rows[1], 233:237]
    rng = random.Random(9)
    for y in range(part.shape[0]):
        for x in range(4):
            part[y, x] = a[rows[0] + y, rng.choice((228, 229, 230, 231, 232))]
    a[rows[0]:rows[1], 224:228] = rule
    p.paste(Image.fromarray(a))


def _left(p, string, x, top, colour=PRINT):
    w = gfxkit.mask_of(string, "narrow").width
    tilted(p, string, (x + w / 2, top + 3.5), colour)


def _staff(p, rows, names):
    for (y0, y1), name in zip(rows, names):
        rowfill(p, (80, y0, 155, y1), t=10)
        rowfill(p, (228, y0, 256, y1), t=8, k=7)
        top = y0 + (y1 - y0 - 7 + 1) // 2
        _left(p, name, 81, top)
        _left(p, "Tokyo", 230, top)


def ci2375(p):
    _move_rule(p, (35, 104))
    for k, rect in enumerate([(39, 24, 98, 33), (40, 36, 77, 44), (80, 36, 155, 44), (159, 36, 223, 44),
                              (228, 36, 256, 44)]):
        rowfill(p, rect, t=10, seed=k)
    _left(p, "Investigators", 41, 25)
    _left(p, "No.", 42, 37)
    _left(p, "Name", 81, 37)
    _left(p, "Phone Number", 161, 37)
    _left(p, "Address", 228, 37)
    _staff(p, [(46, 53), (55, 63), (65, 72), (74, 82), (84, 92), (94, 101)], PEOPLE[:6])


def ci2865(p):
    _move_rule(p, (27, 104))
    _staff(p, [(27, 35), (37, 44), (46, 53), (56, 63), (65, 73), (75, 83), (85, 92), (94, 101)], PEOPLE)


# ---------------------------------------------------------------- maps

BLACK, WHITE = (10, 10, 10), (245, 243, 236)


def _map_ink(rgb):
    """Black lettering with its white halo: the dark strokes, and the white only where it hugs them."""
    gray = rgb.sum(2) // 3
    spread = rgb.max(2) - rgb.min(2)
    dark = (gray < 140) & (spread < 40)
    near = cv2.dilate(dark.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    return dark | near & (gray > 150) & (spread < 45)


def _label(p, string, centre, fill=BLACK, halo=WHITE, slope=0.0):
    tilted(p, string, centre, fill, slope=slope, edge=halo)


def ci2600_0(p):
    for rect in [(4, 0, 47, 12), (97, 4, 116, 16), (164, 6, 188, 18), (81, 85, 101, 97), (112, 90, 140, 102),
                 (66, 184, 105, 198), (3, 159, 28, 172)]:
        wipe(p, rect, _map_ink, grow=1)
    wipe(p, (3, 101, 33, 121), _map_ink, grow=1)
    white = lambda c: (c.sum(2) > 450) & (c[..., 0] > 120)
    wipe(p, (122, 48, 137, 60), white, grow=1)
    wipe(p, (137, 38, 189, 62), lambda c: c[..., 0] > 70, grow=1)  # all sea but the letters
    put(p, "Tokyo", (24, 6), BLACK, font=BOLD, size=12, edge=WHITE, gain=1.8)
    _label(p, "Tokyo", (107, 10))
    _label(p, "Ichikawa", (170, 12))
    _label(p, "Tokyo", (158, 43), (250, 250, 250), (20, 70, 75))
    _label(p, "Destinyla...", (156, 53), (250, 250, 250), (20, 70, 75))
    _label(p, "Yokohama", (91, 91))
    _label(p, "Tokyo Bay", (128, 97))
    put(p, "Kanagawa", (27, 112), BLACK, font=BOLD, size=11, edge=WHITE, width=46, gain=1.8)
    _label(p, "Sagami Bay", (27, 165))
    _label(p, "Miura", (86, 186))
    _label(p, "Peninsula", (86, 196))


def ci2600_1(p):
    for rect in [(148, 0, 170, 12), (162, 28, 189, 42), (22, 68, 43, 82), (9, 92, 41, 104), (133, 188, 163, 201)]:
        wipe(p, rect, _map_ink, grow=1)
    _label(p, "Tateyama", (163, 6))
    _label(p, "Cape Nojima", (160, 36))
    _label(p, "Oshima", (32, 75))
    _label(p, "Mt. Mihara", (28, 98))
    _label(p, "Tokoyo Island", (148, 195))


def bg1410(p):
    black = lambda c: (c.sum(2) < 340) & (c[..., 2] - c[..., 0] < 25)
    for rect in [(80, 2, 98, 11), (1, 15, 20, 24), (72, 40, 93, 49), (161, 28, 178, 37)]:
        wipe(p, rect, black, grow=1)
    ground = (205, 200, 185)
    _label(p, "Tokyo", (89, 6.5), halo=ground)
    _label(p, "Yamanashi", (22, 19.5), halo=ground)
    _label(p, "Kanagawa", (82, 44.5), halo=ground)
    _label(p, "Chiba", (169, 32.5), halo=ground)


def _title(p):
    """Welcome to / TOKOYO ISLAND! on the old lettering's arch."""
    heads = _region((p.height, p.width), [(36, 34), (50, 31), (68, 34), (70, 45), (36, 45)])
    heads |= _region((p.height, p.width), [(82, 37), (92, 33), (100, 33), (110, 38), (110, 45), (82, 45)])

    def old(rgb):
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        teal = (g > 120) & (b > 120) & (r < 170) & (b - r > 35)
        return ~teal & ~heads

    wipe(p, [(0, 36), (2, 24), (8, 20),(30, 12), (45, 4), (75, 2), (100, 8), (118, 20), (137, 28), (132, 41), (110, 34),
             (100, 34), (70, 34), (50, 30), (35, 32), (20, 40), (2, 42)], old, grow=1, radius=3)

    def arch(string, size, mid, base, bend, colour, width):
        face_w = [gfxkit.mask_of(c if c != " " else "i", BOLD, size * S).width / S + 0.8 for c in string]
        k = min(1.0, width / sum(face_w))
        x = mid - sum(face_w) * k / 2
        spots = []
        for c, w in zip(string, face_w):
            cx = x + w * k / 2
            spots.append((c, (cx, base + bend * (cx - 70) ** 2), math.degrees(math.atan(2 * bend * (cx - 70)))))
            x += w * k
        for c, centre, angle in spots:  # edges first so no letter's edge covers its neighbour
            if c != " ":
                put(p, c, centre, (20, 8, 8), font=BOLD, size=size, angle=angle, edge=(20, 8, 8), width=40)
        for c, centre, angle in spots:
            if c != " ":
                put(p, c, centre, colour, font=BOLD, size=size, angle=angle, gain=1.8)

    arch("Welcome to", 10, 68, 8, 0.0016, (252, 252, 252), 74)
    arch("TOKOYO ISLAND!", 13, 72, 23, 0.0022, (235, 40, 10), 134)


def bg1411(p):
    _title(p)
    for rect in [(45, 86, 85, 96), (242, 37, 283, 48), (190, 53, 227, 63), (189, 75, 214, 86), (224, 90, 253, 101),
                 (236, 119, 262, 128), (257, 112, 282, 122), (68, 123, 91, 133), (48, 140, 68, 147),
                 (15, 147, 39, 156), (230, 149, 251, 157), (0, 124, 9, 131), (325, 63, 336, 72)]:
        wipe(p, rect, lambda c: c.sum(2) < 270, grow=1)
    trail = [(79, 149), (111, 155), (110, 161), (78, 154)]
    beach = [(172, 137), (188, 124), (201, 119), (205, 127), (192, 133), (179, 143)]
    for poly in (trail, beach):
        wipe(p, poly, lambda c: c.sum(2) < 270, grow=1)
    wipe(p, [(238, 65), (274, 57), (277, 75), (241, 83)], lambda c: (c[..., 0] < 140) & (c[..., 1] < 100), grow=1)
    wipe(p, [(120, 81), (143, 69), (147, 76), (124, 89)], lambda c: c[..., 0] - c[..., 1] > 30, grow=1)
    wipe(p, (196, 163, 219, 172), lambda c: (c[..., 0] < 60) & (c.sum(2) < 390), grow=1)

    sand, sea = (224, 214, 190), (150, 220, 224)
    ink_ = (25, 12, 5)
    _label(p, "Tokoyo Island", (65, 91), ink_, sea)
    _label(p, "Tourist Association", (65, 100), ink_, sea)
    _label(p, "Ferry Terminal", (262, 43), ink_, sand)
    _label(p, "Fishing Co-op", (209, 58), ink_, sand)
    _label(p, "Police Box", (201, 80), ink_, sand)
    _label(p, "Post Office", (239, 95), ink_, sand)
    _label(p, "Junior High School", (287, 117), ink_, sand)
    _label(p, "Elementary School", (243, 126), ink_, sand)
    _label(p, "Shopping", (257, 68), ink_, sand, slope=-0.15)
    _label(p, "Street", (260, 77), ink_, sand, slope=-0.15)
    _label(p, "Shrine", (80, 128), ink_, sand)
    _label(p, "Lookout", (60, 142), ink_, sand)
    _label(p, "Lighthouse", (28, 153), ink_, sea)
    _label(p, "Hiking Trail", (96, 156), ink_, sand, slope=0.16)
    _label(p, "Beach", (189, 131), ink_, sea, slope=-0.55)
    _label(p, "Swimming Area", (207, 168), (0, 60, 130), sea, slope=-0.18)
    _label(p, "Cape", (240, 153), ink_, sand)
    _label(p, "Boat Route", (137, 81), (170, 25, 5), sea, slope=-0.48)
    scrawl(p, (4, 128), 8, ink_, seed=10)
    scrawl(p, (331, 68), 9, ink_, seed=11)


# ---------------------------------------------------------------- signs

def ci2015(p):
    wipe(p, [(10, 39), (60, 36), (62, 57), (10, 61)], lambda c: (c[..., 2] < 135) & (c.sum(2) > 150), grow=1)
    put(p, "Art Room", (36.5, 48.5), (112, 66, 28), font=BOLD, size=12, angle=-4, width=50, stretch=1.2)


def ci2875(p):
    plate = _region((p.height, p.width), [(10, 75), (64, 81), (64, 93), (10, 89)])  # inside its edges
    surface(p, plate, lambda c: c.sum(2) > 300)
    wide, end = 57, 62.5  # as the original, the line starts beyond the picture's left edge
    put(p, "Evidence Storeroom", (end - wide / 2, 85.6 - 0.11 * (wide / 2 - 23)), (8, 8, 8), angle=6.3, width=wide,
        stretch=1.1, gain=1.8)


def ci2880(p):
    for rect in [(116, 53, 130, 66), (122, 66, 137, 80), (130, 81, 145, 94)]:
        wipe(p, rect, "light", t=30, k=9)
    gold = (222, 206, 158)
    put(p, "Metropolitan", (134.5, 72), gold, font=BOLD, size=9, angle=61, width=60, gain=2.2)
    put(p, "Police", (122, 76), gold, font=BOLD, size=9, angle=61, width=40, gain=2.2)


def ci2885(p):
    wipe(p, [(128, 63), (143, 56), (146, 68), (131, 74)], "light", t=14, k=9)
    tilted(p, "EXIT", (142, 62), (235, 255, 235), slope=-0.4)


def _nameplate(p):
    wipe(p, (61, 99, 89, 106), t=20, k=9)
    tilted(p, "Miyamoto", (71, 102.5),(18, 16, 14))


def bg1296(p):
    wipe(p, (190, 16, 203, 22), t=18, k=5)
    wipe(p, (189, 33, 203, 37), t=10, k=5)
    scrawl(p, (197.5, 19), 8, (90, 55, 20), high=2, seed=12)
    scrawl(p, (196, 35), 11, (150, 100, 50), high=2, seed=13)


# ---------------------------------------------------------------- books, cans, boxes, paper

def ci2115(p):
    paper = lambda c: c.sum(2) < 600
    wipe(p, (10, 0, 108, 19), paper, grow=1)
    for k, (cx, cy, n) in enumerate([(59, 3, 92), (59, 9, 94), (43, 15, 62)]):
        scrawl(p, (cx, cy), n, (70, 70, 70), high=3, seed=20 + k)


def ci2365(p):
    for x in (24, 47):
        wipe(p, (x - 5, 46, x + 6, 70), lambda c: c.sum(2) < 210, grow=1)
        _label(p, "Tea", (x, 58), (20, 25, 15), (200, 225, 170))


def ci2395(p):
    light, dark = (222, 222, 218), (30, 30, 30)
    colfill(p, (138, 23, 149, 71), lambda c: c.sum(2) > 250, (71, 74))        # 運命の法則
    colfill(p, (170, 24, 181, 60), lambda c: c.sum(2) < 999, (23, 24))        # 占星術: the whole paper label
    colfill(p, (220, 23, 230, 72), "light", (72, 75), t=18, k=7)              # 読心術
    wipe(p, (206, 23, 213, 66), "dark", t=20, k=7)
    wipe(p, (235, 23, 242, 76), "dark", t=25, k=7)
    wipe(p, (125, 30, 132, 70), "both", t=20, k=5)
    wipe(p, (248, 26, 256, 72), "both", t=20, k=5)
    for x0, x1, y0, y1 in [(3, 9, 26, 62), (16, 24, 30, 62), (54, 58, 30, 62), (61, 65, 30, 62), (68, 73, 30, 62),
                           (76, 84, 28, 64)]:
        wipe(p, (x0, y0, x1, y1), "both", t=16, k=5)
    upright(p, "Law of Destiny", (143.5, 49), light, 90)
    upright(p, "Astrology", (176, 45), dark, 90)
    upright(p, "Mind Reading", (224.5, 47), light, 90)
    for k, (x, y, n, c) in enumerate([(128.5, 49, 34, (180, 150, 120)), (209.5, 45, 38, (35, 50, 65)),
                                      (238.5, 50, 46, (40, 45, 55)), (252, 49, 40, (185, 185, 180)),
                                      (6, 44, 30, (130, 140, 150)), (20, 46, 28, (170, 165, 160)),
                                      (56, 46, 28, (60, 65, 75)), (63, 46, 28, (60, 65, 75)),
                                      (70.5, 46, 28, (60, 65, 75)), (80, 46, 30, (90, 90, 90))]):
        scrawl(p, (x, y), n, c, angle=90, seed=30 + k)


def ci2605(p):
    """Every panel is repainted in its own gradient and lettered again; the white arc is one shape."""
    white, deep = (242, 244, 250), (32, 42, 122)
    size = (p.height, p.width)
    inner = [(31.5, 29.5), (33.2, 46), (32.5, 61), (29.8, 76), (25, 91), (18, 106), (11, 116.5)]
    outer = [(36.8, 30), (38.4, 41), (37.9, 56), (35.4, 71), (31.4, 86), (25.9, 101), (19.3, 117.5)]

    def oval(centre, axes, turn):
        m = np.zeros(size, np.uint8)
        cv2.ellipse(m, centre, axes, turn, 0, 360, 1, -1)
        return m.astype(bool)

    def widened(m, n):
        return cv2.dilate(m.astype(np.uint8), np.ones((2 * n + 1, 2 * n + 1), np.uint8)).astype(bool)

    red = _region(size, [(36, 95), (57, 99), (53, 123), (31, 119)])
    balloon = oval((49, 68), (8, 13), 10) | _region(size, [(45, 53), (49, 56), (45, 59)])
    face = oval((55, 43), (8, 8), 0)
    right = _region(size, [(38, 30), (76, 35), (56, 126), (20, 118), (26, 101), (32, 86), (36, 71), (38, 56),
                           (39, 41)]) & ~face & ~widened(balloon, 1) & ~widened(red, 1)
    surface(p, right, lambda c: (c[..., 2] - c[..., 0] > 55) & (c[..., 1] < 140))
    left = _region(size, [(10, 27), (32, 30), (34, 46), (33, 61), (30, 76), (25, 91), (18, 106), (11, 116),
                          (10, 116)])
    surface(p, left, lambda c: (c[..., 2] - c[..., 0] > 70) & (c[..., 1] > 95) & (c[..., 1] < 170), degree=1)
    smooth(p, inner + outer[::-1], (240, 241, 244))
    surface(p, oval((49, 68), (6, 11), 10), lambda c: c.sum(2) > 620, degree=1, grain=0.5)
    surface(p, _region(size, [(37, 96), (56, 100), (52, 122), (32, 118)]),
            lambda c: (c[..., 0] > 100) & (c[..., 1] < 60), degree=1)
    surface(p, _region(size, [(78, 35), (90, 37), (69, 128), (57, 126)]),
            lambda c: (c[..., 0] > 170) & (c[..., 1] > 170) & (c[..., 2] < 60), degree=1)
    for string, centre in [("Cooling", (26.5, 58.5)), ("Sheets", (17.5, 54.5))]:
        put(p, string, centre, white, angle=101, stretch=1.1, long=1.15, edge=deep, gain=1.7)
    put(p, "Cools Fast!", (73, 81), (25, 45, 140), font="latin", angle=102, stretch=1.1, long=1.15, gain=1.8)
    put(p, "Adult", (48.8, 68.5), deep, angle=101, long=1.05, stretch=1.1, gain=1.8)
    put(p, "12", (49, 108.5), white, angle=102, stretch=1.15, long=1.3, gain=1.8)
    put(p, "Hours", (39.5, 108), white, angle=102, stretch=1.1, long=1.1, gain=1.8)


def ci2610(p):
    for column in [[(167, 22), (182, 22), (168, 68), (155, 63)], [(152, 41), (167, 46), (154, 77), (140, 71)]]:
        wipe(p, column, lambda c: c.sum(2) < 505, grow=1, radius=3)
    for string, centre in [("The Long", (170, 44)), ("Absence of", (159, 50)), ("the Dead", (147.5, 54))]:
        upright(p, string, centre, (42, 32, 30), 108)
    wipe(p, [(80, 57), (158, 79), (155, 87), (78, 67)], "light", t=16, k=5)    # band blurb
    scrawl(p, (116, 71), 60, (190, 180, 190), angle=16, seed=41)
    scrawl(p, (110, 78), 46, (190, 180, 190), angle=16, seed=42)
    wipe(p, (98, 93, 130, 104), "light", t=25, k=7)                            # author
    tilted(p, "Kakizaki", (113, 98), (225, 218, 225), slope=0.22)


def ci2690(p):
    def letters(c):
        """The title's ink on each ground: dark red cloth, the grey photograph, the white band."""
        gray, red = c.sum(2) // 3, c[..., 0] - c[..., 1]
        y, x = np.mgrid[0:c.shape[0], 0:c.shape[1]]
        photo = (x - 64) ** 2 + (y - 68) ** 2 < 31 ** 2
        band = y > 118 - (x - 27) * 0.27
        return np.where(band, gray < 152,np.where(photo, (gray > 135) | (red > 22) & (gray > 60), gray > 62))

    for glyph in [(54, 28, 69, 43), (60, 44, 74, 59), (64, 54, 79, 68), (67, 66, 83, 82), (75, 80, 90, 97),
                  (80, 95, 95, 112), (85, 109, 101, 126), (90, 124, 106, 142)]:  # 世界の残虐事件簿
        wipe(p, glyph, letters, grow=1)
    wipe(p, [(59, 108), (73, 105), (82, 148), (69, 151)], lambda c: c.sum(2) < 440, grow=1)   # 現代編
    wipe(p, (61, 100, 67, 109), lambda c: c.sum(2) > 330, grow=1)
    y, x = np.mgrid[0:p.height, 0:p.width]
    above = _region((p.height, p.width), [(53, 26), (71, 26), (73, 45), (55, 45)]) & ((x - 64) ** 2 + (y - 68) ** 2
                                                                                      > 30.5 ** 2)
    surface(p, above, lambda c: (c[..., 0] - c[..., 1] > 15) & (c.sum(2) < 200), degree=1, grain=3)  # the red cloth
    pale, brown = (196, 188, 180), (86, 50, 40)
    for string, centre in [("The World's", (83, 70)), ("Most Brutal", (72, 75)), ("Crimes:", (61, 75))]:
        upright(p, string, centre, pale, 68, edge=(30, 20, 18), font="latin")
    upright(p, "The Modern", (71, 128), brown, 76)
    upright(p, "Era", (61, 128), brown, 76)
    wipe(p, [(26, 100), (33, 98), (47, 146), (40, 148)], "dark", t=16, k=5)    # spine
    scrawl(p, (36.5, 123), 44, (70, 65, 62), angle=73, seed=43)


def ci2705(p):
    wipe(p, [(55, 163), (91, 180), (88, 189), (52, 172)], "dark", t=25, k=9)
    tilted(p, "Masazumi", (72, 164.5), (14, 14, 18), slope=0.45)
    tilted(p, "Aoyama", (68, 173.5), (14, 14, 18), slope=0.45)


def bg3000(p):
    wipe(p, (168, 3, 232, 19), lambda c: c.sum(2) < 300, grow=1)

    def title(c):
        r, g = c[..., 0], c[..., 1]
        return (c.sum(2) < 300) | (r - g > 45)

    wipe(p, [(159, 14), (195, 13), (236, 15), (246, 33), (240, 45), (216, 50), (193, 57), (178, 59), (180, 44),
             (160, 43)], title, grow=1, radius=3)
    tilted(p, "Sumino University", (195, 11.5), (18, 16, 16), slope=-0.12)
    tilted(p, "Festival Special!", (198, 20), (18, 16, 16), slope=-0.12)
    red, night = (228, 22, 8), (22, 8, 6)
    for string, centre, size, width in [("CURSE OF", (199, 33), 14, 64), ("MISTER BIG COP!!", (202, 47), 14, 86)]:
        put(p, string, centre, night, font=BRUSH, size=size, angle=-8, width=width, stretch=1.15, edge=night)
        put(p, string, centre, red, font=BRUSH, size=size, angle=-8, width=width, stretch=1.15, gain=1.8)


# ---------------------------------------------------------------- the stalker's letter

# where いつも / 見 / て / いる sit in the two cells, in reading order
BOXED = [[(52, 33), (195, 49), (90, 90), (56, 110), (115, 115), (211, 116), (147, 140), (111, 183)],
         [(85, 11), (148, 18), (172, 39), (48, 63), (22, 85), (86, 92), (175, 93), (110, 114)]]
WORDS = ["ALWAYS", "WATCHING", "YOU"]


def _clone(p, centre, dx=30, slope=0.1):
    """Cover one old box with the handwriting a little further along the same lines."""
    x, y = centre
    if x + dx + 13 > 224:
        dx = -dx
    dy = round(dx * slope)
    patch = p.crop((x + dx - 13, y + dy - 9, x + dx + 13, y + dy + 9))
    # past the sheet's edge the source is see-through: leave the old pixels there
    p.paste(patch, (x - 13, y - 9), patch.getchannel("A").point(lambda v: 255 if v >= 128 else 0))


def _boxed(p, word, centre, slope=0.1):
    """A word ruled into a box, the whole box following the slope of the lines."""
    m = _pixels(word, "narrow")
    wide = m.shape[1] + 4
    box = np.zeros((11, wide), np.uint8) + 1  # 1 paper, 2 ink
    box[0], box[-1], box[:, 0], box[:, -1] = 2, 2, 2, 2
    box[2:2 + m.shape[0], 2:2 + m.shape[1]][m] = 2
    a = np.array(p)
    x0 = round(centre[0] - wide / 2)
    for x in range(wide):
        top = round(centre[1] - 5 + slope * (x - wide / 2))
        for y in range(box.shape[0]):
            if 0 <= x0 + x < p.width and 0 <= top + y < p.height:
                a[top + y, x0 + x, :3] = (190, 182, 174) if box[y, x] == 1 else (16, 20, 24)
    p.paste(Image.fromarray(a))


def _letter(cell):
    def draw(p):
        first = sum(map(len, BOXED[:cell]))
        for centre in BOXED[cell]:
            _clone(p, centre)
        for k, centre in enumerate(BOXED[cell]):
            _boxed(p, WORDS[(first + k) % len(WORDS)], centre)
    return draw


TABLE = {
    "bg1270": [_letter(0), _letter(1)],
    "ci2210": [ci2210], "ci2245": [ci2245], "ci2615": [ci2615], "ci2881": [ci2881], "ci2375": [ci2375],
    "ci2865": [ci2865], "ci2600": [ci2600_0, ci2600_1], "bg1410": [bg1410], "bg1411": [bg1411], "ci2015": [ci2015],
    "ci2875": [ci2875], "ci2880": [ci2880], "ci2885": [ci2885], "bg1285": [_nameplate], "bg1286": [_nameplate],
    "bg1296": [bg1296], "ci2115": [ci2115], "ci2365": [ci2365], "ci2395": [ci2395], "ci2605": [ci2605],
    "ci2610": [ci2610], "ci2690": [ci2690], "ci2705": [ci2705], "bg3000": [bg3000],
}


def main():
    for name in sys.argv[1:] or TABLE:
        for cell, draw in enumerate(TABLE[name]):
            picture, _ = gfxkit.open_cell(name, cell)
            draw(picture)
            gfxkit.save(picture, "props", name, cell)
            print(name, cell)


if __name__ == "__main__":
    main()
