#!/usr/bin/env python3
"""Draw the in-game buttons and menus (sina001, option000, logic002/003, name000, save000, select000, sukima000,
ofdb001, otomono001/002) into gfx/out/menu/.

    python -X utf8 tools/gfx_menu.py

Buttons are a lettering sprite over an unlettered plate sprite: the Japanese comes off by painting the plate's own
colours back into the lettering sprite, and no ink leaves that sprite. Labels without a plate are cleared and redrawn.
Where cells share tiles only one of them is drawn; the others (grey twins, assembled screens) are then rendered from
the result and saved, so that every picture agrees."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import gfxkit  # noqa: E402

GROUP = "menu"
EXACT = False  # set by main(), see see_through_supported()
WHITE = (246, 246, 246)
BUTTON_SHADOW = (90, 24, 16)

# Buttons: image, cell, the lettering sprite's rect, words, font
BUTTONS = [
    ("sina001", 2, (32, 5, 80, 21), "Skip", "latin"),
    ("sina001", 3, (27, 5, 75, 21), "Menu", "latin"),
    ("sina001", 4, (9, 6, 64, 22), "Backlog", "latin"),
    ("sina001", 7, (39, 5, 63, 21), "Back", "latin"),
    ("sina001", 38, (27, 5, 83, 21), "Cancel", "latin"),
    ("sina001", 39, (31, 5, 71, 21), "Next", "latin"),
    ("sina001", 41, (29, 5, 85, 21), "Shortcut", "latin"),
    ("option000", 33, (29, 7, 85, 23), "Cancel", "latin"),
    ("option000", 34, (28, 6, 68, 22), "Reset", "latin"),
    ("option000", 35, (30, 6, 54, 22), "OK", "latin"),
    ("option000", 38, (27, 10, 83, 26), "Switch DS", "latin"),
    ("logic003", 1, (17, 0, 41, 16), "Back", "narrow"),
    ("logic003", 2, (17, 0, 41, 16), "Prior", "narrow"),  # "Previous" is 27 px, the sprite 24
    ("logic003", 3, (17, 0, 41, 16), "Next", "narrow"),
    ("logic003", 4, (16, 0, 64, 16), "Mode", "narrow"),
    ("logic003", 5, (17, 0, 41, 16), "OK", "narrow"),
    ("logic003", 6, (16, 0, 40, 16), "Zoom\nOut", "narrow"),
    ("logic003", 7, (16, 0, 40, 16), "Zoom\nIn", "narrow"),
    ("logic003", 8, (17, 0, 41, 16), "Confirm", "narrow"),
    ("save000", 25, (36, 5, 60, 21), "Back", "latin"),
    ("save000", 27, (28, 6, 100, 22), "Delete All", "latin"),
    ("select000", 20, (36, 5, 60, 21), "Back", "narrow"),
    ("select000", 21, (28, 5, 84, 21), "Sound Archive", "narrow"),
    ("select000", 22, (30, 5, 78, 21), "Menu", "narrow"),
    ("sukima000", 1, (39, 5, 63, 21), "Back", "latin"),
    ("ofdb001", 3, (26, 4, 50, 20), "Back", "latin"),
    ("ofdb001", 7, (24, 4, 56, 20), "Details", "latin"),
    ("otomono002", 11, (37, 5, 61, 21), "Back", "latin"),
    ("otomono002", 12, (32, 5, 64, 21), "Stop", "latin"),
    ("otomono002", 17, (46, 9, 86, 17), "Check All", "narrow"),
]

# Pop-up list of sina001 cell 8: rect of each row's lettering sprites, words at fixed columns. The rows share sprites
# as the Japanese did: "Auto" is one sprite in rows 2 and 4; "Skip" at column 64 of row 4 is the same sprite as column
# 94 of row 3, which therefore has to END in "Skip" ("Skip to Next Choice" cannot be drawn).
ROWS = [((32, 12, 88, 28), [(35, "Backlog")]),
        ((32, 30, 96, 46), [(35, "Auto"), (64, "Play")]),
        ((30, 48, 142, 64), [(35, "Next"), (60, "Choice"), (94, "Skip")]),
        ((32, 66, 112, 82), [(35, "Auto"), (64, "Skip")]),
        ((32, 84, 96, 100), [(35, "Cancel")])]

# Menu entries without a plate (cells 52-61 are their grey twins). x None: centred. Cells 44 and 47 share their first
# 32 columns, so both start at 28: "D" and a blank column are all they have in common there.
ENTRIES = {42: ("Save", None), 43: ("Load", None), 44: ("Delete Data", 28), 45: ("Story Tree", None),
           46: ("Deduction Logic", None), 47: ("Database", 28), 48: ("Options", None), 49: ("Change Name", None),
           50: ("Scenario Select", None), 51: ("Title Screen", None)}

# Option labels, 8 rows high, left aligned
OPTIONS = {0: "To Next Choice", 1: "Save", 2: "Load", 3: "Delete Data", 4: "Database", 5: "Deduction Logic",
           6: "Auto Skip", 7: "Auto Play", 8: "Backlog", 9: "Story Tree", 40: "Message Panel"}

# Logic mode names: words at fixed columns, because the cells are assembled from the same word sprites
MODES = {10: [(28, "Free Cursor"), (71, "Mode")],
         11: [(17, "Keyword"), (57, "Slot"), (84, "Select"), (108, "Mode")],
         12: [(17, "Keyword"), (51, "Select"), (75, "Mode")],
         13: [(3, "Guide"), (26, "Mode")],
         14: [(17, "Keyword"), (51, "List")]}

# Save-slot chapter names
CHAPTERS = {10: "Intro", 11: "Episode 0", 12: "Episode 1", 13: "Episode 2", 14: "Final\nEpisode", 15: "Kagome",
            16: "Kogure", 17: "Yuuka", 18: "Epilogue", 19: "Hitomi", 20: "Scenario Select"}

# Name entry: the two prompts share everything from column 32, so their first words and shadows END left of it:
# cell -> (first word, column after its last pixel)
PROMPTS = {19: ("Sur", 31), 20: ("Given", 28)}
PROMPT_TAIL = (32, "name change")

# Name entry keys: the rect holding the Japanese, words
KEYS = {5: ((30, 2, 62, 18), "Cancel"), 6: ((18, 2, 54, 18), "Delete"), 7: ((18, 2, 54, 18), "Enter"),
        8: ((28, 2, 62, 18), "OK"), 31: ((18, 2, 54, 18), "Back")}

# Class badges: big letter colour, outer ring, inner ring
BADGES = {10: ("S", (222, 197, 139), (16, 24, 24), (82, 74, 49)), 11: ("A", (222, 197, 139), (16, 24, 24), (82, 74, 49)),
          12: ("B", (222, 197, 139), (16, 24, 24), (82, 74, 49)), 13: ("C", (222, 197, 139), (16, 24, 24), (82, 74, 49)),
          14: ("D", (240, 170, 170), (24, 16, 16), (123, 65, 65)), 15: ("-", (246, 246, 246), (24, 24, 24), (82, 82, 82))}

# Narrow-font glyphs the sheet lacks, and shorter descenders for the 8 px labels
EXTRA = {"1": [".#", "##", ".#", ".#", ".#", ".#", ".#", "..", ".."]}
SHORT = {"g": ["...", "...", ".##", "#.#", "#.#", ".##", "..#", "##.", "..."],
         "p": ["...", "...", "##.", "#.#", "#.#", "##.", "#..", "#..", "..."],
         "y": ["...", "...", "#.#", "#.#", "#.#", ".##", "..#", "##.", "..."]}


def glyph(rows):
    return np.array([[c == "#" for c in row] for row in rows])


def narrow(word, short=False, space=4, kern=()):
    """L mask of a word in fonts/narrow.txt. short: descenders end on row 7. space: blank columns between words.
    kern: letter pairs that touch without a blank column."""
    font = dict(gfxkit._pixel_font("narrow"))
    font.update({c: glyph(r) for c, r in EXTRA.items()})
    if short:
        font.update({c: glyph(r) for c, r in SHORT.items()})
    out = np.zeros((9, 256), bool)
    x, last = 0, ""
    for char in word:
        if char == " ":
            x, last = x + space - 1, ""
            continue
        g = font[char]
        if last + char in kern:
            x -= 1
        out[:, x:x + g.shape[1]] |= g
        x, last = x + g.shape[1] + 1, char
    return Image.fromarray(out[:, :x - 1].astype(np.uint8) * 255)


def line(word, font, **kw):
    return narrow(word, **kw) if font == "narrow" else gfxkit.mask_of(word, "latin")


def ink(picture, mask, at, colour, clip=None):
    """Paint the set pixels of mask with its top left at `at`, inside clip only."""
    cx0, cy0, cx1, cy1 = clip or (0, 0, *picture.size)
    m = np.array(mask) >= 128
    for y, x in zip(*np.nonzero(m)):
        px, py = at[0] + int(x), at[1] + int(y)
        if cx0 <= px < min(cx1, picture.width) and cy0 <= py < min(cy1, picture.height):
            picture.putpixel((px, py), (*colour, 255))


def shadowed(picture, mask, at, fill, shadow, clip=None):
    ink(picture, mask, (at[0] + 1, at[1] + 1), shadow, clip)
    ink(picture, mask, at, fill, clip)


def outlined(picture, mask, at, fill, edge, clip=None):
    wide = Image.new("L", (mask.width + 2, mask.height + 2))
    wide.paste(mask, (1, 1))
    wide = Image.fromarray(cv2.dilate(np.array(wide), np.ones((3, 3), np.uint8)))
    ink(picture, wide, (at[0] - 1, at[1] - 1), edge, clip)
    ink(picture, mask, at, fill, clip)


def fits(mask, width, what):
    if mask.width > width:
        raise ValueError(f"{what!r} is {mask.width} px wide, the space {width}")
    return mask


def unletter(picture, name, cell, rect):
    """Show the plate again wherever the lettering sprite covers it inside rect."""
    s = gfxkit.sheet(name)
    x0, y0, x1, y1 = rect
    for (x, y), spots in s.cells[cell][1].items():
        if x0 <= x < x1 and y0 <= y < y1 and len(spots) > 1 and s.shown(spots[:1])[3]:
            under = s.shown(spots[1:])
            if under[3]:
                picture.putpixel((x, y), under)


def clear(picture, rect=None):
    picture.paste((0, 0, 0, 0), rect or (0, 0, *picture.size))


def button(picture, rect, words, font, fill=WHITE, shadow=BUTTON_SHADOW):
    x0, y0, x1, y1 = rect
    lines = words.split("\n")
    cap = 8 if font == "latin" else 7
    if len(lines) == 2:
        tops = [y0 + 1, y0 + 9]
    else:
        tops = [y0 + (y1 - y0 - cap) // 2]
    for word, top in zip(lines, tops):
        mask = fits(line(word, font, kern=("fi",)), x1 - x0, word)
        shadowed(picture, mask, (x0 + (x1 - x0 - mask.width) // 2, top), fill, shadow, rect)


def buttons():
    for name, cell, rect, words, font in BUTTONS:
        picture, _ = gfxkit.open_cell(name, cell)
        unletter(picture, name, cell, rect)
        button(picture, rect, words, font)
        yield name, cell, picture


def popup():
    picture, _ = gfxkit.open_cell("sina001", 8)
    for rect, _ in ROWS:
        unletter(picture, "sina001", 8, rect)
    # a sprite shown in two rows sits on two phases of the background stripes: one tile, so one colour for both (one
    # row shows a stripe pixel 13 red levels off where the Japanese was; see the shared-code note in the report)
    s = gfxkit.sheet("sina001")
    first = {}
    for spot, spots in s.cells[8][1].items():
        if not EXACT and len(spots) > 1 and s.shown(spots[:1])[3]:
            picture.putpixel(spot, first.setdefault(spots[0][0], picture.getpixel(spot)))
    for rect, words in ROWS:
        for x, word in words:
            mask = gfxkit.mask_of(word)
            fits(mask, rect[2] - x, word)
            shadowed(picture, mask, (x, rect[1] + 4), WHITE, (90, 65, 65), rect)
    yield "sina001", 8, picture


def stamps():
    picture, _ = gfxkit.open_cell("sina001", 15)  # the "done" stamp: a tick on the same red seal
    for y in range(16):
        for x in range(16):
            if picture.getpixel((x, y))[3] and (x - 7.5) ** 2 + (y - 7.5) ** 2 <= 38:
                picture.putpixel((x, y), (82, 0, 0, 255))
    draw = ImageDraw.Draw(picture)
    draw.line([(3, 8), (6, 11), (12, 4)], fill=(238, 49, 49, 255), width=2)
    yield "sina001", 15, picture

    picture, _ = gfxkit.open_cell("sina001", 26)  # "Answer" on the grey chip
    ImageDraw.Draw(picture).rectangle((3, 3, 28, 12), fill=(82, 74, 74, 255))
    mask = fits(narrow("Answer"), 26, "Answer")
    shadowed(picture, mask, ((32 - mask.width) // 2, 4), (197, 197, 189), (65, 57, 57), (2, 2, 30, 14))
    yield "sina001", 26, picture


def entries():
    for cell, (words, x) in ENTRIES.items():
        picture, _ = gfxkit.open_cell("sina001", cell)
        clear(picture)
        mask = fits(narrow(words, space=2 if x is not None else 4), picture.width, words)
        x = (picture.width - mask.width) // 2 if x is None else x
        shadowed(picture, mask, (x, 4), (255, 255, 255), (74, 49, 49))
        yield "sina001", cell, picture


def options():
    for cell, words in OPTIONS.items():
        picture, _ = gfxkit.open_cell("option000", cell)
        clear(picture)
        space, kern = 4, ()
        if narrow(words).width > picture.width:
            space = 3
        if narrow(words, space=space).width > picture.width:
            space, kern = 2, ("Lo",)
        mask = fits(narrow(words, short=True, space=space, kern=kern), picture.width, words)
        shadowed(picture, mask, (0, 0), (255, 255, 255), (65, 65, 65))
        yield "option000", cell, picture


def modes():
    for cell, words in MODES.items():
        picture, _ = gfxkit.open_cell("logic003", cell)
        clear(picture)
        for x, word in words:
            # "Slot" is letter-spaced a little: the sprite after it sits where the longer Japanese word ended
            mask = narrow(word)
            if word == "Slot":
                wide = Image.new("L", (mask.width + 3, mask.height))
                letters = [narrow(c) for c in word]
                at = 0
                for letter in letters:
                    wide.paste(letter, (at, 0))
                    at += letter.width + 2
                mask = wide.crop(wide.getbbox()[:1] + (0, wide.getbbox()[2], mask.height))
            outlined(picture, mask, (x, 4), (255, 255, 255), (57, 0, 0))
        yield "logic003", cell, picture


# Verdict stamps (可 / 否): words, type size, fill at the top and at the bottom, rim of the letters
VERDICTS = {19: ("YES", 20, (205, 189, 41), (156, 115, 24), (255, 255, 180)),
            20: ("NO", 25, (106, 65, 98), (32, 8, 32), (255, 189, 238))}


def verdicts():
    """The ring stays; the kanji inside it (which touches it) is cleared to a clean inner edge and lettered anew."""
    for cell, (words, size, top, bottom, rim) in VERDICTS.items():
        picture, _ = gfxkit.open_cell("logic003", cell)
        for y in range(64):
            for x in range(64):
                if (x - 31.5) ** 2 + (y - 31.5) ** 2 < 25.5 ** 2:
                    picture.putpixel((x, y), (0, 0, 0, 0))
        face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf"), size)
        mask = Image.new("L", picture.size)
        ImageDraw.Draw(mask).text((32, 32), words, 255, face, "mm")
        mask = np.array(mask.point(lambda v: 255 if v >= 110 else 0))
        ys = np.nonzero(mask)[0]
        wide = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        ink(picture, Image.fromarray(wide), (0, 0), rim)
        for y in range(int(ys.min()), int(ys.max()) + 1):
            t = (y - ys.min()) / (ys.max() - ys.min())
            colour = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
            ink(picture, Image.fromarray(mask), (0, 0), colour, (0, y, 64, y + 1))
        yield "logic003", cell, picture


def banner():
    picture, _ = gfxkit.open_cell("logic002", 0)
    for y in range(1, 15):  # black with a red stripe: each row is one colour under the letters
        ground = picture.getpixel((5, y))
        for x in range(8, 96):
            picture.putpixel((x, y), ground)
    words = "Deduction Logic"
    letters = [gfxkit.mask_of(c) if c != " " else None for c in words]
    width = sum(m.width + 1 if m else 5 for m in letters) - 1
    x = 8 + (88 - width) // 2
    for m in letters:
        if m:
            shadowed(picture, m, (x, 4), WHITE, (16, 16, 16))
        x += m.width + 1 if m else 5
    yield "logic002", 0, picture


def prompts():
    for cell, (first, end) in PROMPTS.items():
        picture, _ = gfxkit.open_cell("name000", cell)
        clear(picture)
        for x, word in ((end - gfxkit.mask_of(first).width, first), PROMPT_TAIL):
            shadowed(picture, gfxkit.mask_of(word), (x, 4), (238, 238, 238), (24, 24, 24))
        yield "name000", cell, picture


def keys():
    for cell, (rect, words) in KEYS.items():
        picture, _ = gfxkit.open_cell("name000", cell)
        x0, y0, x1, y1 = rect
        ImageDraw.Draw(picture).rectangle((x0, y0, x1 - 1, y1 - 1), fill=picture.getpixel((x0, y0)))
        mask = fits(gfxkit.mask_of(words), x1 - x0, words)
        shadowed(picture, mask, (x0 + (x1 - x0 - mask.width) // 2, 6), WHITE, (106, 115, 115), rect)
        yield "name000", cell, picture


def chapters():
    for cell, words in CHAPTERS.items():
        picture, _ = gfxkit.open_cell("save000", cell)
        clear(picture)
        lines = words.split("\n")
        for word, top in zip(lines, [0, 8] if len(lines) == 2 else [4]):
            mask = fits(narrow(word, short=len(lines) == 2), picture.width, word)
            shadowed(picture, mask, ((picture.width - mask.width) // 2, top), (255, 255, 255), (98, 74, 74))
        yield "save000", cell, picture


def badges():
    small = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf"), 14)
    big = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf"), 19)
    for cell, (letter, colour, outer, inner) in BADGES.items():
        picture, _ = gfxkit.open_cell("select000", cell)
        clear(picture)
        word, tail = Image.new("L", picture.size), Image.new("L", picture.size)
        left = (56 - (small.getlength("Class") + 4 + big.getlength(letter))) / 2
        ImageDraw.Draw(word).text((round(left), 17), "Class", 255, small, "ls")
        ImageDraw.Draw(tail).text((round(left + small.getlength("Class") + 4), 18), letter, 255, big, "ls")
        word, tail = (np.array(m.point(lambda v: 255 if v >= 110 else 0)) for m in (word, tail))
        both = np.maximum(word, tail)
        for size, ring in ((7, outer), (3, inner)):
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
            ink(picture, Image.fromarray(cv2.dilate(both, kernel)), (0, 0), ring)
        ink(picture, Image.fromarray(word), (0, 0), (255, 246, 246))
        ink(picture, Image.fromarray(tail), (0, 0), colour)
        yield "select000", cell, picture


def seen_through():
    """{(x, y) of select000.18: original colour}: pixels of the badge that another copy of it, overlapping it on the
    assembled screen (cell 27), shows through its see-through edge. They cannot change (gfx.py would write that edge)."""
    s = gfxkit.sheet("select000")
    own = {spots[0][0]: xy for xy, spots in s.cells[18][1].items()}
    original, out = s.picture(18), {}
    for spots in s.cells[27][1].values():
        if len(spots) > 1 and not s.old[spots[0][0]]:
            for i, _ in spots[1:]:
                if i in own:
                    out[own[i]] = original.getpixel(own[i])
    return out


def stamped(picture, letters, ground, fill, left=0):
    """"New" on a tag that covers every pixel `letters` marks. The tag lies over a folder icon on some screens, and
    the build cannot make a lettered pixel see-through there without taking the icon with it."""
    ys, xs = np.nonzero(letters)
    ImageDraw.Draw(picture).rounded_rectangle((int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())), 3,
                                              fill=(*ground, 255))
    for y, x in zip(ys, xs):
        picture.putpixel((int(x), int(y)), (*ground, 255))
    mask = narrow("New")
    ink(picture, mask, ((max(int(xs.min()), left) + int(xs.max()) + 1 - mask.width) // 2,
                        (int(ys.min()) + int(ys.max()) + 1 - 7) // 2), fill)


def unread():
    picture, _ = gfxkit.open_cell("select000", 18)
    stamped(picture, np.array(picture)[..., 3] > 0, (148, 123, 74), (255, 255, 255), left=6)
    for spot, colour in ({} if EXACT else seen_through()).items():
        picture.putpixel(spot, colour)
    yield "select000", 18, picture

    picture, _ = gfxkit.open_cell("sukima000", 6)  # here the icon is part of the cell: mark the lettering by colour
    a = np.array(picture)
    letters = np.zeros(a.shape[:2], bool)
    for colour in ((148, 57, 0), (255, 255, 255)):
        letters |= (a[..., :3] == colour).all(2) & (a[..., 3] > 0)
    stamped(picture, letters, (148, 57, 0), (255, 255, 255))
    yield "sukima000", 6, picture


def file_prompt():
    picture, _ = gfxkit.open_cell("ofdb001", 8)
    rect = (51, 64, 173, 78)
    gfxkit.erase(picture, (51, 65, 173, 77), mask=lambda rgb: rgb.sum(2) < 440, grow=1)
    gfxkit.text(picture, "Please select a file.", rect, fill=(74, 74, 65))
    yield "ofdb001", 8, picture


def archive():
    picture, _ = gfxkit.open_cell("otomono001", 0)
    # the glyphs and their grey glow: everything with much green, which neither the splatter nor the dark has
    gfxkit.erase(picture, (6, 3, 122, 34), mask=lambda rgb: rgb[..., 1] > 42, grow=2, radius=4)
    face = ImageFont.truetype(str(gfxkit.ROOT / "fonts" / "OldStandard-Bold.ttf"), 16)
    words, at = "Sound Archive", (13, 24)
    glow = Image.new("L", picture.size)
    ImageDraw.Draw(glow).text(at, words, 255, face, "ls", stroke_width=2)
    glow = glow.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: v * 3 // 4)
    picture.paste((30, 18, 20, 255), mask=glow)
    ImageDraw.Draw(picture).text(at, words, (232, 228, 228, 255), face, "ls")
    yield "otomono001", 0, picture


def table():
    picture, _ = gfxkit.open_cell("otomono002", 0)
    light = lambda rgb: rgb.min(2) > 130  # noqa: E731
    for rect, words in (((48, 30, 110, 43), "Name"), ((140, 30, 224, 43), "Unlock Condition")):
        gfxkit.erase(picture, rect, mask=light)
        gfxkit.text(picture, words, rect, fill=(255, 255, 255))
    rect = (128, 149, 244, 164)
    gfxkit.erase(picture, rect, mask=lambda rgb: rgb.min(2) > 60)
    gfxkit.text(picture, "X Button Check", rect, fill=(255, 255, 255))
    yield "otomono002", 0, picture

    picture, _ = gfxkit.open_cell("otomono002", 5)
    ImageDraw.Draw(picture).rectangle((0, 1, 47, 14), fill=(0, 0, 0, 255))
    gfxkit.text(picture, "Pause", (0, 0, 48, 16), fill=(255, 255, 255))
    yield "otomono002", 5, picture


# cells that only repeat tiles drawn above: the same button in another place, grey twins and assembled screens
REPEATS = {"sina001": [40, *range(52, 62), 69, 70, 86, 87], "option000": [37], "name000": [30], "save000": [29],
           "select000": [27], "sukima000": [7], "ofdb001": [30]}

# Drawn but kept out of the build (saved to work/gfx/menu_blocked/): the assembled screens otomono002 cells 24 and 25
# show these through a see-through overlay sprite, and gfx.py can then neither leave them out nor write them
BLOCKED = {("otomono002", 0), ("otomono002", 5), ("otomono002", 11), ("otomono002", 17)}


def writable(name, cell, picture):
    """A tile shown in a second palette (grey twin) is written back by colour there: where that palette holds one colour
    twice only the first index can be named, so use only colours whose index is the first in every palette showing it."""
    s = gfxkit.sheet(name)
    if s.bpp != 4:
        return picture
    banks = {}
    for _, where in s.cells:
        for spots in where.values():
            for i, bank in spots:
                banks.setdefault(i, set()).add(bank)
    for spot, spots in s.cells[cell][1].items():
        want = picture.getpixel(spot)
        if not want[3] or want == s.shown(spots):
            continue
        i, bank = spots[0]
        allowed = [c for c in range(1, 16)
                   if all(s.pal[b + c] not in [s.pal[b + d] for d in range(1, c)] for b in banks[i])]
        best = min(allowed, key=lambda c: sum((a - b) ** 2 for a, b in zip(s.pal[bank + c], want[:3])))
        picture.putpixel(spot, (*s.pal[bank + best], 255))
    return picture


def see_through_supported():
    """Can gfx.py make a lettering pixel see-through again where the picture shows the plate beneath? Tried on the
    "Skip" button. Where it cannot, main() works round it: nearest colours, a few untouched pixels, BLOCKED."""
    s = gfx.Sheet(bytes(gfxkit.sheet("sina001").data))
    picture = s.picture(2)
    spot, spots = next((xy, v) for xy, v in s.cells[2][1].items()
                       if len(v) > 1 and s.old[v[0][0]] and s.shown(v[1:])[3])
    picture.putpixel(spot, s.shown(spots[1:]))
    s.put(2, picture)
    return s.px[spots[0][0]] == 0


def main():
    global EXACT
    EXACT = see_through_supported()
    out = gfx.ART / GROUP
    for old in out.glob("*.png"):
        old.unlink()
    drawn = {}
    for make in (buttons, popup, stamps, entries, options, modes, banner, prompts, keys, chapters, badges, unread,
                 file_prompt, archive, table, verdicts):
        for name, cell, picture in make():
            if not EXACT:
                picture = writable(name, cell, picture)
            if (name, cell) in BLOCKED and not EXACT:
                spare = gfx.ROOT / "work" / "gfx" / "menu_blocked"
                spare.mkdir(parents=True, exist_ok=True)
                picture.save(spare / f"{name}.{cell}.png")
                continue
            gfxkit.save(picture, GROUP, name, cell)
            drawn.setdefault(name, {})[cell] = picture
    for name, cells in {**REPEATS, **({"otomono002": []} if EXACT else {})}.items():
        if EXACT and name == "otomono002":
            cells = [24, 25, 26]
        done = gfx.Sheet(bytes(gfxkit.sheet(name).data))
        for cell, picture in drawn.get(name, {}).items():
            done.put(cell, picture)
        after = gfx.Sheet(done.bytes())
        for cell in cells:
            picture = after.picture(cell)
            if picture.tobytes() == gfxkit.sheet(name).picture(cell).tobytes():
                continue
            try:
                done.put(cell, picture)  # fails if the picture cannot say what the tiles hold
            except ValueError as e:
                raise ValueError(f"{name}.{cell}: {e}") from None
            gfxkit.save(picture, GROUP, name, cell)
    print(len(list(out.glob("*.png"))), "pictures in", out)


if __name__ == "__main__":
    main()
