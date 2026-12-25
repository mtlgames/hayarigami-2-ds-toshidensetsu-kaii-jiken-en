"""Staff roll: ci6001 and ci6100..ci6180 -> gfx/out/credits/.

The cells are 16 px high sprites whose pixel data is shared between rows and cells, so lettering is done per run of
sprites: a run that shows up again (same blocks, same offsets) gets the very same strip. Brackets and the Japanese
colons live in blocks of their own (KEEP) and stay. After drawing, the images are put together as the build does and
every cell is compared with its picture, which catches a shared block drawn two ways.

    python -X utf8 tools/gfx_credits.py
"""
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import gfxkit  # noqa: E402

WHITE, BLACK = (255, 255, 255, 255), (0, 0, 0, 255)
# Glyphs fonts/narrow.txt does not have (7 rows of capitals + 2 of descenders).
EXTRA = {":": ["..", "..", "..", ".#", "..", "..", ".#", "..", ".."],
         "1":[".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
         ",":["..", "..", "..", "..", "..", ".#", ".#", "#.", ".."],
         "&": [".#..", "#.#.", "#.#.", ".#..", "#.##", "#.#.", ".#.#", "....", "...."]}
# Block starts that hold only a bracket or a colon.
KEEP = {"ci6001": {3072}, "ci6100": {3072, 8192, 13312, 33792},
        "ci6101": {3072, 8192, 13312, 33792},"ci6110": {1536},
        "ci6120": {19456}, "ci6130": {3584}, "ci6140": {2048, 4096}, "ci6150": {3072}, "ci6160": {20480},
        "ci6170": {23552}, "ci6180": {1536}}


COLONS = {13312, 4096}


class Two:
    """Two columns, or a block shared with other rows: the first `n` sprites say a, the rest b."""

    def __init__(self, n, a, b):
        self.n, self.a, self.b = n, a, b


class Parts(tuple):
    """A line built from separate runs of sprites with holes between them: ((n sprites, text), ..)."""


class Narrow(str):
    """A line lettered in the narrow font even where latin would fit."""


def script(writer, *adapters):
    # "Adaptation" has 32 px: "Adapted" is the longest form of the word that goes in.
    return [[Narrow("Script"), writer], [Narrow("Adapted"), adapters[0]], *adapters[1:]]


CHIHIRO, CHIKA, MASASHI = "Chihiro Minagawa", "Chika Nagai", "Masashi Hikida"
HISASHI, NAOKI, MIKI, HIDEKI = "Hisashi Shizuta", "Naoki Yamane", "Miki Mori", "Hideki Kubota"
SCENARIO = {
    0: ["Scenario", "Story Structure", CHIHIRO, "Chief Scenario Director", CHIKA],
    1: ["Episode 0", *script(CHIHIRO, MASASHI, NAOKI)],
    2: ["Episode 1", *script(HISASHI, MASASHI, HISASHI, MIKI, HIDEKI, NAOKI)],
    3: ["Episode 2", *script(CHIHIRO, MASASHI, NAOKI)],
    4: ["Final Episode", [Narrow("Script"), CHIHIRO], MASASHI, [Narrow("Adapted"), MASASHI], HIDEKI, NAOKI],
    5: ["Kagome", *script(MIKI, CHIHIRO, CHIKA, NAOKI)],
    6: ["Yuuka", *script(HISASHI, MIKI, CHIKA, NAOKI)],
    7: ["Kogure", *script(HISASHI, MASASHI, HIDEKI, NAOKI)],
    8: ["Occult Database", "Arimi Yamada", "Noriko Tawara"],
    # The heading is three words in sprites of their own; the middle one is "Final Episode" of cell 4, the dot
    # between it and the last stays. 48 px do not take "Inserted Scenes".
    9: [Parts(((2, "Extra Scene"), (2, "Final Episode"), (2, "Hitomi"))), "Sohei Niikawa"],
}
ELEMENTS = "(Elements Garden)"
# Lines without brackets that are no names.
LATIN = {"Package &", "Manual Design","\u201cThe Song You Must Not Hear\u201d", ELEMENTS}

TEXT = {
    "ci6001": {0: ["Hayarigami 2 DS Staff"], 1: ["Original Version Staff"]},
    "ci6100": {**SCENARIO, 10: ["Interludes", "Ryoji Yanase", "Keiichi Inoue"]},
    "ci6101": SCENARIO,
    "ci6110": {
        0: ["Scenario Supervisor", "Sohei Niikawa"],
        1: ["Character Design", "Ken Sugawara"],
        2: ["Programming", "Shinji Sadafuji", "Yuichi Tsuji", "Kazuma Mukai"],
        3: ["Graphic Design", "Masaya Nishimura", "Shoko Shiho", "Rieko Doi", "Masayuki Adachi"],
        4: ["Sound", "Chihiro Arisaka", "Motoharu Yoshihira"],
        5: ["Debugging", "Taku Matsubayashi", "Hiroyuki Tsujii", "Takeshi Hamazaki"],
    },
    "ci6120": {
        0: ["Sales & Publicity",
            Two(4, "Shogo Kozakai", "Keiichi Inoue"),
            Two(3, "Kenzo Saruhashi", "Hiroki Muramatsu"),
            Two(3, "Tomomi Ato", "Eri Kimura"),
            Two(3, "Yuko Minamitani", "Shuntaro Hakozaki"),
            "Yumiko Sugiura", "Tomohiro Sato"],
        1: ["Web Design", "Naoyuki Sahashi", "Sho Ogasawara", "Takako Kondo"],
        2: ["Package &", "Manual Design", "Yoshimi Shinoda", "Keisuke Maruyama", "Yuki Kameyama"],
    },
    "ci6130": {
        0: ["Logo Design", "Yuki Kameyama"],
        1: ["Special Thanks", "Tsuyoshi Hasegawa", "Daisuke Fuwa", "Akio Fujita", "Atsushi Usui", "Keiji Anazawa"],
        # A hole before the company name: the first word stands left of it.
        2: ["Partner Companies", "Sound Cocktail", Two(3, "Digital", "Hearts Co., Ltd.")],
        3: ["Production Control",  # "Production Management" is 78 px, the brackets leave 72
"Masaaki Kayumi", "Kazuya Takasu"],
        4: ["Director", "Kentaro Kamezawa"],
        5: ["Developer"],  # "Developed by" is 42 px, the brackets leave 40
    },
    "ci6140": {
        0: ["Music", "Ryo Sakai"],
        1: ["Insert Song", "\u201cThe Song You Must Not Hear\u201d",
            [Narrow("Lyrics"), "Noriyasu Agematsu"], ELEMENTS,
            [Narrow("Music & Arrangement"), "Daisuke Kikuta"], ELEMENTS,
            [Narrow("Vocal"), "Haruka Shimotsuki"]],  # "Vocals" is 19 px, the label has 16
        2: ["Main Programming", "Ryoji Yanase"],
        3: ["Programming", "Masahiro Yamamoto", "Atsushi Usui"],
    },
    "ci6150": {
        0: ["Backgrounds", "Daisuke Fuwa", "Akio Fujita"],
        1: ["Background Help",  # "Background Cooperation" is 78 px, the brackets leave 72
"Kako no Sumika", "Rei Kubo", "Shoryutei Enraku", "Taizo Nimoto"],
        2: ["Graphic Design", "Daisuke Fuwa", "Akio Fujita"],
        3: ["Sound Effects", "Daisuke Jimbo"],
        4: ["Direction",
            Two(3, "Atsushi Okumura", "Masamune Hasegawa"),
            Two(3, "Yoshinori Hisada", "Takayuki Kohagura"),
            Two(4, "Yoshiki Sakurai", "Hideharu Nakajima")],
    },
    "ci6160": {
        0: ["Sales & Publicity",
            Two(4, "Yasuyo Hase", "Shogo Kozakai"),
            Two(3, "Kenzo Saruhashi", "Junichi Miki"),
            Two(4, "Mihoko Amaike", "Tomomi Ato"),
            "Keiichi Inoue",
            Two(4, "Tetsuhisa Seko", "Yoshinori Tatauchi"),
            Two(2, "Takashi Suzuki", "Naoyuki Sahashi")],
        1: ["Package & Manual Design", "Yoshimi Shinoda"],
        2: ["Development Support", "Tatsuya Izumi", "Toshihiko Kojima", "Tsuyoshi Hasegawa", "Yuki Kameyama"],
    },
    "ci6170": {
        0: ["Special Thanks",
            Two(3, "Tomoko Shibuya", "Fujio Iioka"),
            Two(4, "Yoshihiro Ishii", "Sho Kozuma"),
            Two(3, "Shohei Asano", "Isamu Ota"),
            Two(4, "Masashi Okada", "Bungo Ogisu"),
            Two(3, "Kenji Sawano", "Asuka Nomura"),
            Two(4, "Kazuhisa Morishita", "Shinya Yada"),
            "Toru Yokoyama"],
        # The block that reads "Co., Ltd." in Japanese is one for all rows, before some names and after another:
        # it stays empty and each English name carries its own ending.
        1: ["Thanks", Narrow("Q'tron"),  # "With Thanks to" is 46 px, the brackets leave 40
            Two(3, "", Narrow("Happinet Corporation")),
            Two(3, "", Narrow("Daisuke Jimbo Office")),
            Two(3, "", Narrow("Fontworks Japan")),
            Two(4, Narrow("Pole To Win Co., Ltd."), ""),
            Two(3, "", Narrow("Garumadappa Inc."))],
        2: ["Thanks",
            Two(3, "", Narrow("Run & Gun Co., Ltd.")),
            Narrow("Human Academy Nagoya"),
            Two(3, "", Narrow("Broccoli Co., Ltd.")),
            Narrow("NIS America, Inc."), Narrow("Rosenqueen Company")],
    },
    "ci6180": {
        0: ["Director", "Ryoji Yanase"],
        1: ["Producer", "Sohei Niikawa"],
        2: ["Executive Producer", "Koichi Kitazumi"],
        3: ["Planned & Produced by"],  # with "and" the word gaps close to 2 px and the words run together
    },
}
LEFT_COLUMNS = {("ci6150", 4), ("ci6170", 0)}  # two-column lists that start flush in the original
CENTRE_OF_CELL ={("ci6170", 1), ("ci6170", 2)}  # company lists: as near the middle as their own blocks allow


def rows(s, k):
    """The sprite rows of cell k: [(y in the picture, [(x, width, block start), ..]), ..]."""
    ncer = s.sec[b"RECN"]
    count, attr, off, mapping = struct.unpack_from("<HHII", ncer, 0x18)
    base, stride = 0x18 + off, 16 if attr & 1 else 8
    n, _, first = struct.unpack_from("<HHI", ncer, base + k * stride)
    found = []
    for i in range(n):
        a0, a1, a2 = struct.unpack_from("<HHH", ncer, base + count * stride + first + 6 * i)
        w, _ = gfx.ndsgfx.OBJ_SIZES[a0 >> 14][a1 >> 14]
        start = ((a2 & 0x3FF) << (mapping & 7)) * 64
        found.append(((a0 & 0xFF ^ 0x80) - 0x80, (a1 & 0x1FF ^ 0x100) - 0x100, w, start))
    left, top = min(f[1] for f in found), min(f[0] for f in found)
    return [(y - top, sorted((x - left, w, start) for yy, x, w, start in found if yy == y))
            for y in sorted({f[0] for f in found})]


def narrow_word(word):
    parts = []
    for c in word:
        glyph = (np.array([[p == "#" for p in line] for line in EXTRA[c]]) if c in EXTRA
                 else gfxkit._pixel_font("narrow")[c])
        parts += [glyph, np.zeros((len(glyph), 1), bool)]
    return np.hstack(parts[:-1])


def mask(string, room):
    """(bool mask, top row in the 16 px sprite): latin if it fits, else narrow, else narrow with 2 px word gaps."""
    if not isinstance(string, Narrow):
        m = np.array(gfxkit.mask_of(string)) > 127
        if m.shape[1] <= room - 2:
            return m, 4
    words = [narrow_word(w) for w in string.split(" ")]
    for gap in (4, 3, 2):
        space = np.zeros((words[0].shape[0], gap), bool)
        m = np.hstack([p for w in words for p in (space, w)][1:])
        if m.shape[1] <= room - 2 or gap == 3 and m.shape[1] <= room:  # a clear word gap before an outline
            break
    if m.shape[1] > room:
        raise ValueError(f"{string!r} is {m.shape[1]} px wide, its sprites {room}")
    return m, 5


def letter(part, covered, kept, string, align, middle):
    """The 16 px strip of one run of sprites (RGBA array, same size as `part`, the original). kept: the columns under
    a sprite that stays, where ink would go into its shared block."""
    strip = np.zeros_like(part)
    if not string:
        return strip
    covered = covered & ~kept
    columns = np.flatnonzero(covered.any(0))
    x0, x1 = columns[0], columns[-1] + 1
    ink, top = mask(string, x1 - x0)
    high, wide = ink.shape
    old = np.flatnonzero(part[..., 3].any(0))
    if align == "cell":
        x = middle - wide // 2
    elif align == "left":
        x = old[0] + 1
    elif align == "start":
        x = x0
    elif align == "end":
        x = x1 - wide
    elif align == "right":
        x = old[-1] - wide
    else:
        x = (old[0] + old[-1] + 1 - wide) // 2
    if wide > x1 - x0 - 2:  # a line as wide as its sprites loses the outline at both ends
        x = x0 + (x1 - x0 - wide) // 2
    elif align not in ("start", "end"):
        x = max(x0 + 1, min(x, x1 - 1 - wide))
    whole = np.zeros(covered.shape, np.uint8)
    whole[top:top + high, x:x + wide] = ink[:16 - top]
    if (whole.astype(bool) & ~covered).any():
        raise ValueError(f"{string!r}: letters fall between its sprites")
    edge = cv2.dilate(whole, np.ones((3, 3), np.uint8)).astype(bool)
    strip[edge & covered] = BLACK
    strip[whole.astype(bool) & covered] = WHITE
    return strip


def segments(sprites, spec, keep):
    """[(sprites of one run, text), ..]"""
    runs = [[]]
    for sprite in sprites:
        if sprite[2] in keep:
            runs.append([])
        else:
            runs[-1].append(sprite)
    runs = [r for r in runs if r]
    if isinstance(spec, Parts):
        every, runs = iter([p for r in runs for p in r]), []
        for n, _ in spec:
            runs.append([next(every) for _ in range(n)])
        spec = [text for _, text in spec]
    elif isinstance(spec, Two):
        runs, spec = [runs[0][:spec.n], runs[0][spec.n:]], [spec.a, spec.b]
    elif isinstance(spec, str):
        spec = [spec]
    if len(runs) != len(spec):
        raise ValueError(f"{len(runs)} runs of sprites for {spec}")
    return list(zip(runs, spec))


def draw(name):
    s = gfxkit.sheet(name)
    keep, done, pictures = KEEP[name], {}, {}
    # The column layout first: its left-aligned names are reused by the centred first cell.
    order = sorted(TEXT[name], key=lambda k: (name in ("ci6100", "ci6101") and k == 0, k))
    for k in order:
        original = np.array(gfxkit.open_cell(name, k)[0])
        picture = original.copy()
        lines = [(y, sprites) for y, sprites in rows(s, k) if any(p[2] not in keep for p in sprites)]
        specs = TEXT[name][k]
        if len(lines) != len(specs):
            raise ValueError(f"{name}.{k}: {len(lines)} rows, {len(specs)} lines of text")
        for (y, sprites), spec in zip(lines, specs):
            bracketed = any(p[2] in keep - COLONS for p in sprites)
            kept = np.zeros(original.shape[1], bool)  # columns of the sprites that stay as they are
            for x, w, start in sprites:
                if start in keep:
                    kept[x:x + w] = True
            for run, string in segments(sprites, spec, keep):
                left, right = run[0][0], max(x + w for x, w, _ in run)
                covered = np.zeros((16, right - left), bool)
                for x, w, _ in run:
                    covered[:, x - left:x - left + w] = True
                covered &= ~(kept[left:right] & (original[y:y + 16, left:right, 3] > 0))
                key = tuple((x - left, w, start) for x, w, start in run)
                # Names are all narrow, so that one list has one font; bracketed headings take latin where it fits.
                if string and not bracketed and string not in LATIN:
                    string = Narrow(string)
                if key not in done:
                    align = "centre"
                    if name in ("ci6100", "ci6101") and not bracketed and string not in ("Script", "Adapted") and k:
                        align = "right" if name == "ci6101" and k in (8, 9) else "left"
                    if (name, k) in LEFT_COLUMNS and isinstance(spec, Two):
                        align = "left"
                    if string == "Digital":
                        align = "end"
                    elif string == "Hearts Co., Ltd.":
                        align = "start"
                    if (name, k) in CENTRE_OF_CELL:
                        align = "cell"
                    strip = letter(original[y:y + 16, left:right], covered, kept[left:right], string, align,
                                   original.shape[1] // 2 - left)
                    done[key] = (string, strip)
                if done[key][0] != string:
                    raise ValueError(f"{name}.{k} y{y}: shared blocks say {done[key][0]!r} and {string!r}")
                picture[y:y + 16, left:right][covered] = done[key][1][covered]
        pictures[k] = Image.fromarray(picture)
        gfxkit.save(pictures[k], "credits", name, k)
    check(name, pictures)


def check(name, pictures):
    s = gfx.Sheet(bytes(gfxkit.sheet(name).data))
    for k, picture in sorted(pictures.items()):
        s.put(k, picture)
    s.old = bytes(s.px)
    for k, picture in sorted(pictures.items()):
        differ = (np.array(s.picture(k)) != np.array(picture)).any(2)
        if differ.any():
            ys, xs = np.nonzero(differ)
            raise ValueError(f"{name}.{k}: {differ.sum()} pixels changed by another cell, "
                             f"x {xs.min()}-{xs.max()} y {ys.min()}-{ys.max()}")


if __name__ == "__main__":
    for image in TEXT:
        draw(image)
        print(image, len(TEXT[image]), "cells")
