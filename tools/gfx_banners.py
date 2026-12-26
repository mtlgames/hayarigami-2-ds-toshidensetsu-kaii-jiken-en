#!/usr/bin/env python3
"""Group banners: the Deduction Logic headlines (ci4xxx), the result cards (ci8xxx), the PASS/FAIL stamps (ci91xx)
and the class marks (ci92xx).

    python -X utf8 tools/gfx_banners.py
"""
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfxkit  # noqa: E402

FACE = str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf")

HEADLINES = {
    "ci4000": "What Lay Hidden Under the Mirror...", "ci4001": "Seen Through the Mail Slot",
    "ci4002": "The Haunting of Room 202", "ci4003": "The Forger Is...",
    "ci4004": "Keiichi Kasuga's Death and Yukino", "ci4005": "The Bruises on the Body", "ci4006": "Kokuanten",
    "ci4100": "A Faint Unease", "ci4101": "The Purpose of the Bug", "ci4102": "Kazushi Nogami",
    "ci4103": "Nogami's Death", "ci4104": "Mai or Wakana...", "ci4105": "Mai and Wakana's Connection",
    "ci4200": "The White Mist in the Photo", "ci4201": "The Truth of Rio Igarashi's Death",
    "ci4202": "What the Spirit Photo Means...", "ci4203": "Who Moved the Naraku", "ci4204": "The Bloodstained Hairbrush",
    "ci4205": "The Motive for the Actor's Murder", "ci4206": "The Message in the Photo", "ci4207": "Mail from the Dead",
    "ci4208": "The Source of the Unease", "ci4209": "Sayaka Tsuji's Proxy", "ci4300": "Who Took the Organs...",
    "ci4301": "The Culprit's Identity", "ci4302": "What Feels Wrong About the Crime",
    "ci4303": "The Return of the Dead", "ci4304": "On Tani's Actions", "ci4400": "The Girl of Unknown Origin",
    "ci4401": "The Old Woman's Ring", "ci4500": "The Bloodstained Woman", "ci4501": "What I Can Do...",
    "ci4600": "Momoyo Hishida's Cause of Death", "ci4601": "The Two and Hosaka",
    "ci4602": "The Changing Urban Legend", "ci4603": "The Pursuer's Identity",
}

# image: (small line, title lines, index of the red letter in the title or None)
CARDS = {
    "ci8000": ("Episode 0", ["Kokuanten"], None),
    "ci8010": ("Episode 1", ["Precognitive Dream"], None),
    "ci8020": ("Episode 2", ["Spirit Photo"], None),
    "ci8030": ("Final Episode", ["Hayarigami"], 4),
    "ci8040": ("Kogure", ["The Elevator", "Ghost"], None),
    "ci8050": ("Yuuka", ["The Manufactured", "Urban Legend"], None),
    "ci8060": ("Kagome", ["Zashiki-warashi"], None),
}
TAB = "Overall Rating"
CLASS_AT = 172  # the game lays the class mark (ci92xx) over the card's lower band from x 174 on

STAMPS = {"ci9104": "PASS", "ci9105": "FAIL"}
CLASSES = {"ci9200": "S", "ci9201": "A", "ci9202": "B", "ci9203": "C", "ci9204": "D", "ci9205": "-"}


def line_mask(string, size):
    """(L mask of the line, height of its capitals above the baseline). The mask's baseline is at row 24."""
    face = ImageFont.truetype(FACE, size)
    left, _, right, _ = face.getbbox(string, anchor="ls")
    im = Image.new("L", (right - left, 32), 0)
    ImageDraw.Draw(im).text((-left, 24), string, 255, face, "ls")
    return np.array(im), -face.getbbox("H", anchor="ls")[1]


def place(shape, mask, x, baseline):
    """The line mask on a canvas of the picture's shape, its left at x, its baseline at row `baseline`."""
    im = Image.new("L", (shape[1], shape[0]), 0)
    im.paste(Image.fromarray(mask), (x, baseline - 24))
    return np.array(im)


def grow(mask, n, round_=False):
    kind = cv2.MORPH_ELLIPSE if round_ else cv2.MORPH_RECT
    return cv2.dilate(mask, cv2.getStructuringElement(kind, (2 * n + 1, 2 * n + 1)))


def shift(mask, dx, dy):
    return cv2.warpAffine(mask, np.float32([[1, 0, dx], [0, 1, dy]]), (mask.shape[1], mask.shape[0]))


def ink(a, mask, colour, at=128):
    a[mask >= at] = (*colour, 255)


def headlines():
    # one size for all: the largest at which the longest line, edge and shadow included, fits 244 px
    size = next(s for s in (16, 15, 14, 13)
                if max(line_mask(t, s)[0].shape[1] for t in HEADLINES.values()) + 3 <= 244)
    for name, string in HEADLINES.items():
        picture, _ = gfxkit.open_cell(name)
        right = picture.getchannel("A").getbbox()[2]
        for smaller in range(4):  # the longest one shrinks a little rather than pass the original's right margin
            mask, cap = line_mask(string, size - smaller)
            x = right - mask.shape[1] - 2
            if x >= 1:
                break
        a = np.array(picture)
        gfxkit.erase(picture, (0, 0, *picture.size), clear=True)
        a[:] = 0
        baseline = 15
        m = place(a.shape[:2], mask, x, baseline)
        edge = grow(m, 1)
        ink(a, shift(edge, 1, 1), (32, 8, 8))
        ink(a, edge, (65, 32, 24), 110)
        # cream fill, paler at the top; half-covered pixels take a middle tone so the small letters stay smooth
        rows = np.arange(a.shape[0])
        top = baseline - cap
        for y in rows:
            fill = (255, 255, 255) if y < top + cap * 0.55 else (230, 230, 230) if y < top + cap * 0.8 else (213, 205, 205)
            a[y][m[y] >= 150] = (*fill, 255)
            a[y][(m[y] >= 70) & (m[y] < 150)] = (156, 131, 131, 255)
        gfxkit.save(Image.fromarray(a), "banners", name)
    return size


def stone(a, mask, seed):
    """Letter a card line: mottled grey-pink with a black edge and drop shadow, like the frame."""
    edge = grow(mask, 1)
    ink(a, shift(edge, 1, 1), (0, 0, 0))
    ink(a, edge, (0, 0, 0), 110)
    rnd = random.Random(seed)
    tones = [(205, 189, 189), (189, 172, 172), (180, 164, 164), (164, 148, 148), (139, 123, 123)]
    for y, x in zip(*np.nonzero(mask >= 120)):
        a[y, x] = (*rnd.choices(tones, (4, 5, 4, 2, 1))[0], 255)
    for y, x in zip(*np.nonzero((mask >= 60) & (mask < 120))):
        a[y, x] = (90, 82, 82, 255)


def cards():
    for name, (small, title, red) in CARDS.items():
        picture, _ = gfxkit.open_cell(name)
        # the old lettering: the tab's inside, above and right of the middle line, and below it; frame lines stay
        for rect in ((5, 8, 59, 21), (65, 17, 229, 27), (15, 27, 229, 36), (60, 36, 229, 41), (15, 41, 229, 63)):
            gfxkit.erase(picture, rect, clear=True)
        gfxkit.text(picture, TAB, (5, 8, 59, 21), fill=(189, 172, 172), edge=(0, 0, 0), font="narrow")
        a = np.array(picture)

        small_mask = line_mask(small, 14)[0]
        left_of = 18 + small_mask.shape[1] + 8  # where a title to the right of the small line starts
        ends = [227, CLASS_AT][-len(title):]  # how far each line may go

        def fits(s, start):
            return all(start + line_mask(t, s)[0].shape[1] <= end for t, end in zip(title, ends))

        sizes = (22, 21, 20, 19, 18, 17, 16)
        beside = len(title) == 2 or fits(20, left_of)
        # else the small line goes above, and the title gets the lower band up to the class mark
        size = next(s for s in sizes if fits(s, left_of if beside else 18) and (beside or s <= 20))
        stone(a, place(a.shape[:2], small_mask, 18 if beside else 70, 57 if beside else 32), name + "s")  # above: clear of the tab
        x0 = left_of if beside else 18
        for i, string in enumerate(title):
            mask = line_mask(string, size)[0]
            x = x0 + (i * 14 if beside else 0)  # the second line steps in, as the Japanese does
            x = min(x, ends[i] - mask.shape[1])
            baseline = (39 + i * 20) if len(title) == 2 else 57
            m = place(a.shape[:2], mask, x, baseline)
            stone(a, m, f"{name}{i}")
            if red is not None:
                face = ImageFont.truetype(FACE, size)
                lo = x + round(face.getlength(string[:red]))
                hi = x + round(face.getlength(string[:red + 1]))
                part = np.zeros_like(m)
                part[:, lo:hi] = m[:, lo:hi]
                ink(a, part, (189, 24, 8), 100)
        gfxkit.save(Image.fromarray(a), "banners", name)


def stamps():
    for name, word in STAMPS.items():
        picture, _ = gfxkit.open_cell(name)
        a = np.array(picture)
        yy, xx = np.mgrid[0:64, 0:64]
        box = picture.getchannel("A").getbbox()
        cx, cy = (box[0] + box[2] - 1) / 2, (box[1] + box[3] - 1) / 2
        radius = np.hypot(xx - cx, yy - cy)
        a[radius < 25.6] = 0  # inside the ring
        big, _ = line_mask(word, 24)
        ys = np.nonzero(big.max(1))[0]
        crop = Image.fromarray(big[ys[0]:ys[-1] + 1])
        width, height = 44, 21
        crop = np.array(crop.resize((width, height), Image.LANCZOS))
        m = np.zeros((64, 64), np.uint8)
        x, y = round(cx - width / 2 + 0.5), round(cy - height / 2 + 0.5)
        m[y:y + height, x:x + width] = crop
        if name == "ci9104":
            light = (255, 255, 180)
            fills = [(213, 189, 41), (189, 156, 41), (180, 139, 32), (156, 115, 24)]
        else:
            light = (255, 189, 238)
            fills = [(106, 49, 90), (82, 32, 57), (57, 24, 49), (32, 8, 32)]
        ink(a, grow(m, 1), light, 150)
        for row in range(y, y + height):
            a[row][m[row] >= 105] =(*fills[min((row - y) * 4 // height, 3)], 255)
        gfxkit.save(Image.fromarray(a), "banners", name)


def classes():
    for name, letter in CLASSES.items():
        picture, _ = gfxkit.open_cell(name)
        colours = [c[:3] for n, c in sorted(picture.getcolors(4096), reverse=True) if c[3] == 255]
        light = max(colours, key=sum)
        dark = min(colours, key=sum)
        mid = colours[0]  # the commonest: the body of the glow
        near = lambda want: min(colours, key=lambda c: sum(abs(c[i] - want[i]) for i in range(3)))
        pale = near([(mid[i] + light[i]) // 2 for i in range(3)])
        shade = near([(mid[i] + 2 * dark[i]) // 3 for i in range(3)])
        word, _ = line_mask("Class", 14)
        big, _ = line_mask(letter if letter != "-" else "\u2013", 20)
        total = word.shape[1] + 4 + big.shape[1]
        x = (64 - total) // 2
        m = np.maximum(place((24, 64), word, x, 17), place((24, 64), big, x + word.shape[1] + 4, 18))
        a = np.zeros((24, 64, 4), np.uint8)
        ink(a, grow(m, 2, True), dark, 100)
        ink(a, grow(m, 1), shade, 120)
        ink(a, m, mid, 110)
        a[:11][m[:11] >= 110] = (*pale, 255)
        gfxkit.save(Image.fromarray(a), "banners", name)


def main():
    size = headlines()
    cards()
    stamps()
    classes()
    print(f"banners drawn, headlines at {size} px")


if __name__ == "__main__":
    main()
