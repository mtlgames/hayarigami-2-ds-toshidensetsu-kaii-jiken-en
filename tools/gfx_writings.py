#!/usr/bin/env python3
"""Draw the messages the story shows as pictures (mail screens, writing on doors and walls, clippings, monitors).

    python -X utf8 tools/gfx_writings.py [NAME ..]

Only the old strokes are masked; what stood under them is carried through from the surroundings."""
import functools
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

GROUP = "writings"
S = 4  # supersampling
# glyphs fonts/narrow.txt does not have yet, same 9 rows
EXTRA = {",": ["..", "..", "..", "..", "..", "..", ".#", ".#", "#."],
         "!": ["#", "#", "#", "#", "#", ".", "#", ".", "."],
         ">": ["...", "...", "#..", ".#.", "..#", ".#.", "#..", "...", "..."],
         "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
         "3": ["##.", "..#", "..#", ".#.", "..#", "..#", "##.", "...", "..."],
         "4": ["..#.", ".##.", "#.#.", "#.#.", "####", "..#.", "..#.", "....", "...."],
         "5": ["###", "#..", "#..", "##.", "..#", "..#", "##.", "...", "..."],
         "8": [".#.", "#.#", "#.#", ".#.", "#.#", "#.#", ".#.", "...", "..."]}


def orig(name):
    return np.array(gfxkit.open_cell(name)[0]).astype(int)


def save(a, name, cell=0):
    gfxkit.save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), GROUP, name, cell)


def glyph(char):
    if char in EXTRA:
        return np.array([[c == "#" for c in row] for row in EXTRA[char]])
    return gfxkit._pixel_font("narrow")[char]


def width(string):
    return sum(2 if c == " " else glyph(c).shape[1] for c in string) + len(string) - 1


def small(a, string, x, y, colour, slope=0.0, gap=1, space=2, alpha=1.0):
    """Pixel text from (x, y), the top of its first capital; each letter steps down the slope, itself upright."""
    at = x
    for char in string:
        if char != " ":
            g = glyph(char)
            top = y + round((at - x) * slope)
            h, w = g.shape
            part = a[top:top + h, at:at + w, :3]
            part[g[:part.shape[0], :part.shape[1]]] = (part[g[:part.shape[0], :part.shape[1]]] * (1 - alpha)
                                                       + np.array(colour) * alpha).astype(int)
        at += (space if char == " " else glyph(char).shape[1]) + gap
    return at


def polygon(size, points):
    """Coverage 0..1 of a polygon given in picture coordinates."""
    big = np.zeros((size[0] * S, size[1] * S), np.uint8)
    cv2.fillPoly(big, [np.round(np.array(points) * S).astype(np.int32)], 255)
    return cv2.resize(big, size[::-1], interpolation=cv2.INTER_AREA) / 255.0


def blend(a, colour, cover):
    m = cover[..., None]
    a[..., :3] = np.round(a[..., :3] * (1 - m) + np.array(colour) * m)


# ---- mail screens -------------------------------------------------------------------------------------------------
PHONES = {"ci2485": ["You're next"], "ci2486": ["I'm coming", "for you"], "ci2487": ["Be happy"],
          "ci2488": ["Why did", "you run?"], "ci2489": ["Coming to", "get you,", "Takako..."],
          "ci2495": ["I'm right", "here... Come", "and get me,", "quick..."]}
ALONG, DOWN = np.array((0.958, 0.287)), np.array((-0.287, 0.958))  # the screen's own axes


@functools.cache
def blank_screen():
    """The screen without any message: all six pictures are one photo, so each pixel is the lightest of the six, and
    what is dark in all of them at once is taken from its neighbours."""
    ims = np.stack([orig(name) for name in PHONES])
    pick = ims[..., :3].sum(3).argmax(0)
    light = np.take_along_axis(ims, pick[None, :, :, None], 0)[0]
    inside = polygon(light.shape[:2], [(161, 38.7), (211.5, 53.1), (194, 105), (144.5, 91)]) > 0.99
    level = light[..., :3].sum(2)
    around = cv2.medianBlur(light[..., :3].astype(np.uint8), 7).astype(int)
    rest = inside & (around.sum(2) - level > 7)
    light[rest, :3] = around[rest]
    return light, inside


def phones(name):
    a = orig(name)
    light, inside = blank_screen()
    strokes = inside & (light[..., :3].sum(2) - a[..., :3].sum(2) > 10)
    strokes = (cv2.dilate(strokes.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & inside
    a[strokes] = light[strokes]
    ink, size = (68, 64, 62), a.shape[:2]
    top = np.array((161.0, 39.0))  # left end of the line under the status bar

    def at(u, v):
        return top + ALONG * u + DOWN * v

    lines = PHONES[name]
    for n, string in enumerate(lines):
        x, y = np.round(at(2, 1.5 + 10 * n)).astype(int)
        small(a, string, x, y, ink, slope=0.29)
    v = max(19, 10 * len(lines) + 2)
    for u in range(1, 49, 3):  # the dashed rule under the message
        blend(a, ink, polygon(size, [at(u, v), at(u + 1.6, v), at(u + 1.6, v + 1), at(u, v + 1)]) * 0.85)
    x, y = np.round(at(13, v + 3)).astype(int)
    small(a, "-END-", x, y, ink, slope=0.29)

    # soft keys, widened to hold English
    blue, pale = (38, 76, 100), (226, 222, 205)
    old = polygon(size, [(141.5, 92.8), (158.5, 97.8), (155, 108), (138.8, 103)])
    old = np.maximum(old, polygon(size, [(175.5, 103.3), (194.5, 108.8), (191.5, 118.8), (173, 113.5)]))
    around = a[..., :3].copy().astype(np.uint8)
    # the glass between the two keys, to fill where the old keys and their arrows were
    glass = cv2.inpaint(around, (old > 0).astype(np.uint8), 3, cv2.INPAINT_TELEA).astype(int)
    a[old > 0, :3] = glass[old > 0]
    base = np.array((142.8, 94.0))
    for u, label, w in ((0, "Back", 19), (29, "Reply", 21)):
        corner = base + ALONG * u
        blend(a, blue, polygon(size, [corner, corner + ALONG * w, corner + ALONG * w + DOWN * 10.5,
                                      corner + DOWN * 10.5]))
        x, y = np.round(corner + ALONG * ((w - width(label)) / 2) + DOWN * 1.2).astype(int)
        small(a, label, x, y, pale, slope=0.29)
    for u, side in ((21.5, -1), (26.5, 1)):  # the arrows pointing at the keys
        tip = base + ALONG * (u + 1.5 * side) + DOWN * 5
        blend(a, blue, polygon(size, [tip, tip - ALONG * 3 * side - DOWN * 2.5, tip - ALONG * 3 * side + DOWN * 2.5]))
    save(a, name)


# ---- shared: healing and brush lettering ---------------------------------------------------------------------------
def heal(a, mask, radius=4, grain=1.0, seed=1):
    """Take the masked strokes out: shapes and edges carried in from their rim (Telea), then the surface's own grain,
    borrowed from clean pixels nearby."""
    rgb = a[..., :3].astype(np.uint8)
    void = a[..., 3] < 128  # see-through margins hold no surface to carry in
    out = cv2.inpaint(rgb, (mask | void).astype(np.uint8), radius, cv2.INPAINT_TELEA).astype(float)
    fine = rgb.astype(float) - cv2.GaussianBlur(rgb, (0, 0), 1.5)
    clean = ~(cv2.dilate((mask | void).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    mask = mask & ~void
    rng = np.random.default_rng(seed)
    left = mask.copy()
    ys, xs = np.nonzero(mask)
    for reach in (8, 14, 22, 32, 48, 70):
        for _ in range(12):
            dy, dx = rng.integers(-reach, reach + 1, 2)
            sy, sx = np.clip(ys + dy, 0, a.shape[0] - 1), np.clip(xs + dx, 0, a.shape[1] - 1)
            take = left[ys, xs] & clean[sy, sx]
            out[ys[take], xs[take]] += fine[sy[take], sx[take]] * grain
            left[ys[take], xs[take]] = False
    a[mask, :3] = np.round(np.clip(out, 0, 255))[mask]


def grown(mask, by=1):
    return cv2.dilate(mask.astype(np.uint8), np.ones((2 * by + 1,) * 2, np.uint8)) > 0


def brush(size, lines, font="CaveatBrush.ttf", embolden=0.0):
    """Coverage at S x of lines of brush lettering: (text, centre x, centre y of the capitals, width, cap height,
    turn in degrees, anticlockwise)."""
    big = np.zeros((size[0] * S, size[1] * S), np.uint8)
    face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / font), 200)
    cap = -face.getbbox("H", anchor="ls")[1]
    for string, cx, cy, w, h, turn in lines:
        left, top, right, bottom = face.getbbox(string, anchor="ls")
        line = Image.new("L", (right - left, bottom - top), 0)
        ImageDraw.Draw(line).text((-left, -top), string, 255, face, "ls")
        sx, sy = w * S / line.width, h * S / cap
        line = line.resize((w * S, round(line.height * sy)), Image.LANCZOS)
        middle = -top * sy - h * S / 2  # row of the capitals' middle
        layer = Image.new("L", (size[1] * S, size[0] * S), 0)
        layer.paste(line, (round(cx * S - w * S / 2), round(cy * S - middle)))
        layer = layer.rotate(turn, Image.BICUBIC, center=(cx * S, cy * S))
        big = np.maximum(big, np.array(layer))
    if embolden:
        r = round(embolden * S)
        big = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
    return big


def down(big):
    return cv2.resize(big, (big.shape[1] // S, big.shape[0] // S), interpolation=cv2.INTER_AREA) / 255.0


def clouds(shape, scale, seed):
    """Smooth noise 0..1."""
    rng = np.random.default_rng(seed)
    low = rng.random((shape[0] // scale + 2, shape[1] // scale + 2)).astype(np.float32)
    return cv2.resize(low, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)


# ---- blood on the door --------------------------------------------------------------------------------------------
DOORS = {
    "ci2260": [("YOU'RE", 68, 36, 80, 30, 3), ("NEXT", 74, 84, 72, 34, 3)],
    "ci2261": [("DON'T", 66, 18, 66, 22, 3), ("STRAY", 72, 47, 70, 22, 3), ("FROM THE", 68, 77, 82, 21, 3),
               ("DREAM!", 73, 106, 76, 22, 3)],
}


def bloody(a):
    red = (a[..., 0] - a[..., 1] > 24) & (a[..., 0] - a[..., 2] > 24)
    red[:, :45] = False  # the door frame on the left is brown of itself
    red[112:, :70] = False  # the knob plate
    return red


@functools.cache
def clean_door():
    """Both pictures are one photo of the door: each takes from the other what its own letters hide."""
    one, two = orig("ci2260"), orig("ci2261")
    first, second = grown(bloody(one), 2), grown(bloody(two), 2)
    door = one.copy()
    door[first & ~second] = two[first & ~second]
    heal(door, first & second, 5)
    return door


def door(name):
    a = orig(name)
    gone = grown(bloody(a), 2)
    a[gone] = clean_door()[gone]
    size = a.shape[:2]
    big = brush(size, DOORS[name], embolden=0.35)
    rng = np.random.default_rng(len(name) + int(name[2:]))
    for string, cx, cy, w, h, _ in DOORS[name]:
        for x in np.linspace(cx - w / 2 + 6, cx + w / 2 - 6, max(3, w // 22)):
            x = int((x + rng.uniform(-5, 5)) * S)
            rows = np.nonzero(big[int((cy - h) * S):int((cy + h * 0.7) * S), x] > 128)[0]
            if not len(rows):
                continue
            y = int((cy - h) * S) + rows[-1] - S
            end = y + int(rng.uniform(4, 11) * S)
            cv2.line(big, (x, y), (x, end), 255, int(1.1 * S))
            cv2.circle(big, (x, end), int(0.95 * S), 255, -1)
    cover = np.clip(down(big) * 1.25, 0, 1)
    body = clouds(size, 9, 3)[..., None]
    ink = np.array((96, 14, 4)) * (1 - body) + np.array((158, 56, 28)) * body
    wet = cover * (0.9 + 0.1 * clouds(size, 3, 4))
    a[..., :3] = np.round(a[..., :3] * (1 - wet[..., None]) + ink * wet[..., None])
    save(a, name)


# ---- scratched on a wall ------------------------------------------------------------------------------------------
def wall(name):
    a = orig(name)
    grey = a[..., :3].sum(2).astype(np.float32) / 3
    # the wall's own light, read past the strokes
    bright = cv2.morphologyEx(grey, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    bright = cv2.GaussianBlur(bright, (0, 0), 7)
    strokes = grey < bright - 34
    strokes[:14] = strokes[:, :8] = strokes[:, -8:] = False
    heal(a, grown(strokes, 1), 6)
    size = a.shape[:2]
    lines = [("YOU'RE", 56, 61, 86, 46, -3), ("TOMORROW", 178, 66, 134, 46, -3)]
    big = brush(size, lines)
    # scratched, not painted: ragged edges and dry gaps
    rng = np.random.default_rng(5)
    shift = [(clouds(big.shape, 9, s) - 0.5) * 9 for s in (6, 7)]
    ys, xs = np.mgrid[0:big.shape[0], 0:big.shape[1]].astype(np.float32)
    big = cv2.remap(big, xs + shift[0].astype(np.float32), ys + shift[1].astype(np.float32), cv2.INTER_LINEAR)
    cover = down(big)
    ghost = np.roll(cover, (2, 2), (0, 1)) * 0.3  # the second pass of the nail
    cover = np.clip(np.maximum(cover * 1.2, ghost) * (0.72 + 0.4 * clouds(size, 3, 8))
                    - (rng.random(size) < 0.07) * 0.35, 0, 1)
    blend(a, (20, 17, 16), cover)
    save(a, name)


# ---- note in the torch light --------------------------------------------------------------------------------------
def note(name):
    a = orig(name)
    grey = (a[..., :3].sum(2) / 3).astype(np.float32)
    local = cv2.medianBlur(grey.astype(np.uint8), 11).astype(np.float32)
    strokes = (grey < local - 18) | (grey < 40)
    window = np.zeros_like(strokes)
    window[56:118, 22:104] = True
    heal(a, grown(strokes & window, 1), 4)
    size = a.shape[:2]
    big = brush(size, [("Come no", 52, 66, 52, 12, 7), ("closer to", 63, 87, 58, 12, 7),
                       ("Mai Miyamoto", 60, 108, 78, 12, 7)])
    blend(a, (10, 10, 28), np.clip(down(big) * 1.35, 0, 1))
    save(a, name)


# ---- flat lettering laid on a tilted thing -------------------------------------------------------------------------
def flat(string, sx=1, sy=1, bold=0):
    """A line of the narrow pixel font as a big S x mask, each pixel sx by sy (picture pixels)."""
    m = np.zeros((9, width(string)), np.uint8)
    at = 0
    for char in string:
        if char != " ":
            g = glyph(char)
            m[:g.shape[0], at:at + g.shape[1]] |= g.astype(np.uint8) * 255
        at += (2 if char == " " else glyph(char).shape[1]) + 1
    big = cv2.resize(m, (round(m.shape[1] * sx * S), round(9 * sy * S)), interpolation=cv2.INTER_NEAREST)
    if bold:
        big = cv2.dilate(big, np.ones((1, round(bold * S) + 1), np.uint8))
    return big


def lay(size, big, centre, angle):
    """Coverage of a flat S x mask put on the picture with its middle at centre, turned `angle` degrees clockwise."""
    h, w = big.shape
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), -angle, 1)
    matrix[:, 2] += (centre[0] * S - w / 2, centre[1] * S - h / 2)
    return down(cv2.warpAffine(big, matrix, (size[1] * S, size[0] * S), flags=cv2.INTER_LINEAR))


# ---- newspaper clipping -------------------------------------------------------------------------------------------
def clipping(name):
    a = orig(name)
    size = a.shape[:2]
    angle = 77.5  # the columns run down the page, leaning as the book lies
    ahead = np.array((np.cos(np.radians(angle)), np.sin(np.radians(angle))))
    across = np.array((ahead[1], -ahead[0]))  # toward the tops of the sideways letters

    def quad(middle, length, breadth):
        m = np.array(middle)
        return [m + ahead * u + across * v for u, v in ((-length / 2, -breadth / 2), (length / 2, -breadth / 2),
                                                        (length / 2, breadth / 2), (-length / 2, breadth / 2))]

    head, box = (157.5, 60), (173.5, 44.5)
    # old headline and box off; the strip the English needs is cleared to the same paper
    grey = a[..., :3].sum(2) / 3
    strip = polygon(size, quad((158, 59), 68, 20)) + polygon(size, [(161, 22), (171, 21), (180, 62), (170, 63)])
    paper = cv2.morphologyEx(a[..., :3].astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    paper = cv2.GaussianBlur(paper, (0, 0), 1.6).astype(int)
    ink = (strip > 0.3) & (grey < paper.sum(2) / 3 - 9)
    a[ink, :3] = paper[ink]
    heal_box = polygon(size, [(161, 22), (171, 21), (180, 61), (170, 63)]) > 0.3
    a[heal_box, :3] = paper[heal_box]
    for n, string in enumerate(("STILL NO TRACE", "OF THE CULPRIT")):
        middle = np.array(head) + across * (4.2 - 8.6 * n)
        blend(a, (38, 34, 33), np.clip(lay(size, flat(string, bold=0.3), middle, angle) * 1.25, 0, 1))
    blend(a, (52, 47, 46), polygon(size, quad(box, 40, 18)))
    for n, string in enumerate(("UNSOLVED", "MURDERS")):
        middle = np.array(box) + across * (4.2 - 8.4 * n)
        blend(a, (226, 219, 208), np.clip(lay(size, flat(string), middle, angle) * 1.05, 0, 1))
    save(a, name)


# ---- television caption -------------------------------------------------------------------------------------------
def news(name):
    a = orig(name)
    band = np.zeros(a.shape[:2], bool)
    band[86:104, 134:] = True
    white = band & (a[..., :3].sum(2) > 345)
    gone = grown(white, 1) & band
    for y in np.nonzero(gone.any(1))[0]:  # along the row, so the scan lines stay
        holes, clean = np.nonzero(gone[y])[0], np.nonzero(band[y] & ~gone[y] & (a[y, :, 2] > a[y, :, 0] + 12))[0]
        source = clean if len(clean) > 3 else np.nonzero(band[y - 2] & ~gone[y - 2])[0]
        row = y if len(clean) > 3 else y - 2
        for c in range(3):
            a[y, holes, c] = np.interp(holes, source, a[row, source, c])
    big = flat("WOMAN BURNED TO DEATH? BODY F...", sy=1.75, bold=0.35)
    cover = lay(a.shape[:2], big, (138 + big.shape[1] / S / 2, 96.5), 0.6)
    lines = 0.92 + 0.08 * (np.arange(a.shape[0]) % 2)[:, None]
    blend(a, (232, 232, 240), np.clip(cover * 1.15, 0, 1) * lines)
    save(a, name)


# ---- web board on a monitor ----------------------------------------------------------------------------------------
def rowwise(a, mask, seed=2):
    """Fill the masked pixels from clean ones of the same row: a monitor's scan lines and shading run along it."""
    rng = np.random.default_rng(seed)
    source = a.copy()
    near = grown(mask, 1)
    for y, x in zip(*np.nonzero(mask)):
        for reach in (10, 24, 60, 200):
            lo = max(0, x - reach)
            clean = np.nonzero(~near[y, lo:x + reach + 1])[0] + lo
            if len(clean) >= 6:
                around = source[y, clean, :3]
                middle = around[np.argsort(around.sum(1))][len(clean) // 6: -(len(clean) // 3) or None]
                a[y, x, :3] = middle[rng.integers(len(middle))]
                break


def pen_strokes(a, area, depth=12):
    """Pixels darker than their own row's surroundings, inside area."""
    grey = (a[..., :3].sum(2) / 3).astype(np.uint8)
    local = cv2.morphologyEx(grey, cv2.MORPH_CLOSE, np.ones((1, 9), np.uint8))
    local = cv2.medianBlur(local, 5)
    return area & (local.astype(int) - grey > depth)


def lean(size, x0, y0, x1, slope, up=6, low=7):
    """The band of a sloping line of text: from x0 to x1 about the row y0 + (x - x0) * slope."""
    ys, xs = np.mgrid[0:size[0], 0:size[1]]
    offset = ys - (y0 + (xs - x0) * slope)
    return (xs >= x0) & (xs < x1) & (offset >= -up) & (offset <= low)


def board(name):
    a = orig(name)
    size = a.shape[:2]
    ink, red, blue = (26, 28, 28), (92, 26, 22), (30, 40, 96)
    posts = [(120, 85, 0.185, "15. Chi-mama> Is this a real dead body?"),
             (118, 103, 0.16, "14. FIN> Seriously gross"),
             (117, 122, 0.133, "13. Eme> Dahmer and Chikatilo would be all over this"),
             (115, 141, 0.105, "12. Miharu> I heard it was pretty gruesome, and yeah..."),
             (113, 159, 0.07, "11. Yot-chan> Ugh, too gross"),
             (112, 177.5, 0.04, "10. Eme> |8> |Old news, dude lol")]
    links = [(1, 6, 0.21, "...Shijimi", blue), (1, 23, 0.19, "Over Here", blue), (1, 45, 0.16, "B Incident", red),
             (1, 71, 0.13, "Don't Look Yet", blue), (1, 97, 0.1, "Tonight's Side Dish", blue),
             (1, 122, 0.07, "...Lania", blue), (1, 147, 0.04, "Remote Control", blue), (1, 173, 0.02, "...-san", blue)]
    gone = np.zeros(size, bool)
    for x, y, slope, _ in posts:
        gone |= pen_strokes(a, lean(size, x, y, 320, slope), 21)
    for x, y, slope, _, _ in links:
        band = lean(size, 0, y, 64, slope, 24 if y < 10 else 11, 11)
        tinted = band & (((a[..., 2] - a[..., 0]) > 18) | ((a[..., 0] - a[..., 1]) > 18))
        gone |= tinted | pen_strokes(a, band, 19)
    # the form: labels, then the two buttons with their frames
    for x0, y0, x1, y1 in ((113, 0, 136, 12), (110, 12, 136, 24), (109, 30, 131, 45)):
        area = np.zeros(size, bool)
        area[y0:y1, x0:x1] = True
        gone |= pen_strokes(a, area, 9)
    gone |= pen_strokes(a, lean(size, 132, 46, 195, 0.25, 7, 7), 9)
    gone |= pen_strokes(a, lean(size, 130, 60, 194, 0.24, 7, 12), 9)
    rowwise(a, grown(gone, 1))
    rng = np.random.default_rng(7)
    for x, y, slope, string in posts:
        at = x
        for part, colour in zip(string.split("|"), (ink, red, ink)):
            at = small(a, part.rstrip(), at, round(y - 3 + (at - x) * slope), colour, slope, alpha=0.93) - 1
            at += 3 if part.endswith(" ") else 0
        for tx in range(at + 9, 318, 3):  # the time stamp: texture only
            ty = round(y + 1 + (tx - x) * slope) + int(rng.integers(-1, 2))
            if (tx - at) % 24 and 0 <= ty < size[0]:
                a[ty, tx, :3] = a[ty, tx, :3] * 0.5
    for x, y, slope, string, colour in links:
        end = small(a, string, x, round(y - 3), colour, slope)
        for ux in range(x, min(end - 1, size[1])):  # the underline of a link
            uy = round(y + 6 + (ux - x) * slope)
            a[uy, ux, :3] = a[uy, ux, :3] * 0.45 + np.array(colour) * 0.55
    for string, x, y, slope in (("Name", 114, 2, 0.28), ("E-mail", 111, 15, 0.28), ("Subject", 109, 33, 0.27),
                                ("Text Color", 135, 44, 0.25)):
        small(a, string, x, y, ink, slope, alpha=0.85)
    for string, x, y, w in (("Send", 133, 59, 24), ("Reload", 162, 66, 33)):
        corners = [(x, y), (x + w, y + w * 0.24), (x + w - 2, y + w * 0.24 + 12), (x - 2, y + 12)]
        line = np.zeros(size, np.uint8)
        cv2.polylines(line, [np.round(corners).astype(np.int32)], True, 1)
        a[line > 0, :3] = a[line > 0, :3] * 0.55
        small(a, string, x + (w - width(string)) // 2, round(y + 3 + (w - width(string)) / 2 * 0.24), ink, 0.24)
    save(a, name)


# ---- theatre poster ------------------------------------------------------------------------------------------------
def poster(name):
    a = orig(name)
    size = a.shape[:2]
    grey = (a[..., :3].sum(2) / 3).astype(np.uint8)
    local = cv2.morphologyEx(grey, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    light = grey.astype(int) - local > 14
    zones = [(24, 12, 34, 79), (26, 88, 102, 111), (26, 110, 85, 141), (110, 17, 117, 75), (109, 81, 117, 121),
             (10, 93, 14, 108)]
    gone = np.zeros(size, bool)
    for x0, y0, x1, y1 in zones:
        inside = np.zeros(size, bool)
        inside[y0:y1, x0:x1] = True
        if (y0, x1) == (88, 102):  # the title's letters are outlines: take what they enclose as well
            solid = cv2.morphologyEx(((light | (a[..., 0] - a[..., 2] > 45)) & inside).astype(np.uint8),
                                     cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
            gone |= solid
        else:
            gone |= light & inside
    heal(a, grown(gone, 1), 3)

    # title: hollow white letters, as the original's
    big = brush(size, [("THE ROAD", 63, 93.5, 68, 10, 0), ("TO DEATH", 63, 106, 68, 10, 0)],
                font="OldStandard-Bold.ttf", embolden=0.25)
    outline = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * S + 1,) * 2))
    blend(a, (214, 212, 208), np.clip(down(outline) * 1.2, 0, 1))
    blend(a, (48, 24, 20), np.clip(down(big) * 1.05 - 0.05, 0, 1))
    name_line = "Rio Igarashi"
    small(a, name_line, 62 - width(name_line) // 2, 113, (208, 205, 198), alpha=0.9)

    # everything too small to read at this size stays texture
    rng = np.random.default_rng(3)

    def scribble(x0, y0, length, step, high, shade, sideways=False):
        at = 0
        while at < length:
            word = int(rng.integers(3, 9))
            for i in range(at, min(at + word, length)):
                for j in range(high):
                    if rng.random() < 0.62:
                        x, y = (x0 + j, y0 + i) if sideways else (x0 + i, y0 + j)
                        a[y, x, :3] = a[y, x, :3] * (1 - step) + np.array(shade) * step
            at += word + 2

    scribble(27, 14, 62, 0.6, 4, (190, 190, 186), sideways=True)
    scribble(31, 123, 46, 0.55, 2, (170, 168, 162))
    scribble(31, 127, 50, 0.5, 2, (170, 168, 162))
    scribble(29, 132, 44, 0.6, 3, (188, 186, 180))
    scribble(29, 137, 38, 0.45, 1, (160, 158, 154))
    scribble(112, 20, 52, 0.5, 3, (185, 185, 182), sideways=True)
    scribble(111, 84, 34, 0.45, 4, (170, 150, 145), sideways=True)
    save(a, name)


# ---- spreadsheet --------------------------------------------------------------------------------------------------
def clone(a, grey, text_at, box):
    """Take the lettering in box out by borrowing, from the empty sheet, the place whose stripes and rules line up
    best with what surrounds the box."""
    x0, y0, x1, y1 = box
    left, top, right, bottom = max(x0 - 6, 0), y0 - 5, x1 + 6, y1 + 5
    ring = ~text_at[top:bottom, left:right]
    here = grey[top:bottom, left:right]
    best = None
    for dy in range(-55, 70):
        for dx in range(0, 180):
            sy, sx = slice(top + dy, bottom + dy), slice(left + dx, right + dx)
            if right + dx > a.shape[1] or bottom + dy > a.shape[0] or top + dy < 40 or text_at[sy, sx].any():
                continue
            diff = (here - grey[sy, sx])[ring]
            score = (diff - diff.mean()).std()
            if best is None or score < best[0]:
                best = score, dy, dx
    _, dy, dx = best
    source = a[top + dy:bottom + dy, left + dx:right + dx, :3].astype(np.float32)
    weight = ring.astype(np.float32)
    off = (source - a[top:bottom, left:right, :3]).astype(np.float32) * weight[..., None]
    field = cv2.GaussianBlur(off, (0, 0), 7) / np.maximum(cv2.GaussianBlur(weight, (0, 0), 7), 1e-3)[..., None]
    source = np.clip(np.round(source - field), 0, 255)
    part = a[top:bottom, left:right]
    stroke = (source.sum(2) - part[..., :3].sum(2) > 52) | (part[..., 0] - part[..., 1] > 14)
    stroke = grown(stroke & ~ring, 1) & ~ring
    if x0 == 0:  # the sheet's edge: faint part-strokes of the cut-off characters, take the strip whole
        stroke[y0 - top:y1 - top, :18] = True
    part[stroke, :3] = source[stroke]
def pixels(a, string, x, y, colour, font="latin", alpha=1.0):
    """A line of one of the pixel fonts with its capitals' top left at (x, y); what falls off the picture is cut."""
    m = np.array(gfxkit.mask_of(string, font)) > 0
    ys, xs = np.nonzero(m)
    keep = (xs + x >= 0) & (xs + x < a.shape[1]) & (ys + y < a.shape[0])
    ys, xs = ys[keep], xs[keep]
    a[ys + y, xs + x, :3] = a[ys + y, xs + x, :3] * (1 - alpha) + np.array(colour) * alpha


def table(name):
    a = orig(name)
    size = a.shape[:2]
    words = [(0, 70, 76, 83), (0, 88, 29, 102), (0, 105, 38, 121), (101, 89, 165, 104)]  # x0, y0, x1, y1
    text_at = np.zeros(size, bool)
    for x0, y0, x1, y1 in words:
        text_at[y0:y1, x0:x1] = True
    grey = a[..., :3].sum(2) / 3
    for x0, y0, x1, y1 in words:
        clone(a, grey, text_at, (x0, y0, x1, y1))
    ink = (28, 30, 26)
    for string, right, y in (("...a Shirosaki)", 74, 72), ("...21", 28, 91), ("...Tachikawa", 74, 109)):
        pixels(a, string, max(1, right - gfxkit.mask_of(string).width), y, ink, alpha=0.92)
    label = "<Deceased>"
    pixels(a, label, 133 - gfxkit.mask_of(label).width // 2, 92, (104, 24, 14))
    save(a, name)


# ---- case file on a monitor ---------------------------------------------------------------------------------------
def case_file(name):
    ink, red = (26, 30, 26), (112, 22, 22)
    cells = [np.array(gfxkit.open_cell(name, k)[0]).astype(int) for k in (0, 1)]

    def clear(a, area):
        # the glass is lit smoothly: one surface fitted to all of it, the lettering left out round by round
        ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]] / 256
        terms = np.stack([xs ** i * ys ** j for i in range(5) for j in range(5 - i)], 2)
        fit = np.ones(a.shape[:2], bool)
        for _ in range(5):
            coef = np.linalg.lstsq(terms[fit], a[fit, :3].astype(float), rcond=None)[0]
            shade = terms @ coef
            below = shade.sum(2) / 3 - a[..., :3].sum(2) / 3
            fit = np.abs(below) < 14
        bullets = a[..., 2] - a[..., 1] > 14
        strokes = area & ~bullets & ((below > 13) | (a[..., 0] - a[..., 1] > 14))
        gone = grown(strokes, 1) & area
        clean = (~gone & fit).astype(np.float32)[..., None]
        grain = a[..., :3] - shade
        rng = np.random.default_rng(4)
        ys, xs = np.nonzero(gone)
        out = shade[ys, xs]
        left = np.ones(len(ys), bool)
        for reach in (8, 16, 32, 64, 100):
            for _ in range(16):
                dy, dx = rng.integers(-reach, reach + 1), rng.integers(-reach, reach + 1)
                sy, sx = np.clip(ys + dy, 0, a.shape[0] - 1), np.clip(xs + dx, 0, a.shape[1] - 1)
                take = left & (clean[sy, sx, 0] > 0)
                out[take] += grain[sy[take], sx[take]]
                left &= ~take
        a[ys, xs, :3] = np.clip(np.round(out), 0, 255)

    def line(a, text, x, y, slope):
        """Words of latin pixel text down a slope; a part in *stars* is the file's red."""
        at = x
        for n, part in enumerate(text.split("*")):
            for k, word in enumerate(part.split(" ")):
                at += 4 if k else 0
                for char in word:
                    top = y + round((at - x) * slope)
                    pixels(a, char, at, top, red if n % 2 else ink, alpha=0.95)
                    at += gfxkit.mask_of(char).width + 1

    # the upper part of the page
    a = cells[0]
    size = a.shape[:2]
    area = np.zeros(size, bool)
    for x, y, x1, slope, up, low in ((60, -1, 150, 0.25, 10, 10), (60, 13, 185, 0.25, 9, 11), (50, 85, 190, 0.22, 12, 17),
                                     (40, 112, 120, 0.22, 9, 10), (40, 141, 256, 0.23, 9, 11)):
        area |= lean(size, x, y, x1, slope, up, low)
    area[182:, 30:150] = True  # the tops of the next line, which the lower picture shows whole
    area[0:77, 0:13] = True  # the index of names
    area[0:22, 17:28] = True
    area[76:100, 0:24] = True
    clear(a, area)
    line(a, "...ruled an accident.", 72, 1, 0.25)
    line(a, "Investigation closed.", 62, 14, 0.25)
    big = brush(size, [("Yutaka Shirosaki (23)", 118, 99, 132, 12, -12.5)], font="OldStandard-Bold.ttf", embolden=0.2)
    blend(a, ink, np.clip(down(big) * 1.2, 0, 1))
    line(a, "Category: *Unnatural Death*", 44, 109, 0.22)
    line(a, "Address: Room 202, Mikumo Apartments (Tokyo...", 41, 138, 0.23)
    for row, letter in enumerate("TNHMYRW"):
        y = 17 + round(row * 8.2)
        pixels(a, letter, max(0, 7 - round(y * 0.09)), y, ink, "narrow", 0.9)
    for string, y in (("Se", 5), ("So", 13)):
        pixels(a, string, 19, y, ink, "narrow", 0.9)
    pixels(a, "Foreign", 0, 79, ink, "narrow", 0.9)
    pixels(a, "list", 1, 89, ink, "narrow", 0.9)
    save(a, name, 0)

    # the lower part
    a = cells[1]
    size = a.shape[:2]
    area = np.zeros(size, bool)
    for y, slope, x1 in ((3, 0.13, 185), (17, 0.125, 210), (33, 0.11, 210), (49, 0.12, 244), (64, 0.13, 250),
                         (80, 0.14, 252), (98, 0.135, 256), (116, 0.16, 256), (134, 0.17, 200)):
        area |= lean(size, 27 - y // 9, y, x1, slope, 10, 14 if y >= 80 else 10)
    area[0:11, 236:] = False
    clear(a, area)
    for n, (string, slope) in enumerate((("Called in by the landlord,", 0.12),
                                         ("officers of the local station went", 0.12),
                                         ("to the scene and found the body", 0.12),
                                         ("in the room.", 0.12),
                                         ("The autopsy ruled the cause of death", 0.125),
                                         ("*starvation*.", 0.125),
                                         ("There was no money in the room, and the", 0.13),
                                         ("stomach held what appeared to be", 0.135),
                                         ("*newspaper*.", 0.14),
                                         ("The rent had often been overdue.", 0.145),
                                         ("Ruled death by starvation due to poverty.", 0.15),
                                         ("Investigation closed.", 0.155))):
        line(a, string, round(37 - n * 1.55), 1 + round(n * 13.4), slope)
    save(a, name, 1)


DRAW = {name: functools.partial(phones, name) for name in PHONES}
DRAW["bg1191"] = functools.partial(case_file, "bg1191")
DRAW.update({"ci2405": functools.partial(poster, "ci2405"), "bg1190": functools.partial(table, "bg1190")})
DRAW["ci3085"] = functools.partial(board, "ci3085")
DRAW.update({"ci2296": functools.partial(clipping, "ci2296"), "ci3000": functools.partial(news, "ci3000")})
DRAW.update({name: functools.partial(door, name) for name in DOORS})
DRAW.update({"ci3005": functools.partial(wall, "ci3005"), "ci2325": functools.partial(note, "ci2325")})


def main():
    for name in sys.argv[1:] or DRAW:
        DRAW[name]()


if __name__ == "__main__":
    main()
