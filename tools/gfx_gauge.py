#!/usr/bin/env python3
"""The number in the Courage gauge (anime0007, cells 18-25: 零 to 七) as digits 0 to 7.

    python -X utf8 tools/gfx_gauge.py"""
from PIL import Image

import gfxkit

GROUP, NAME, FIRST = "gauge", "anime0007", 18
INK, WHITE, RED = (65, 0, 0, 255), (255, 255, 255, 255), (246, 57, 65, 255)
DIGITS = [  # 6 rows each: the cells of 1 to 4 are 8 rows high, and the edge takes one above and one below
    ".##. #..# #..# #..# #..# .##.", ".#. ##. .#. .#. .#. ###", ".##. #..# ...# ..#. .#.. ####",
    "###. ...# .##. ...# ...# ###.", "..#. .##. #.#. #### ..#. ..#.", "#### #... ###. ...# ...# ###.",
    ".##. #... ###. #..# #..# .##.", "#### ...# ..#. ..#. .#.. .#.."]


def digit(rows, size, edge):
    picture = Image.new("RGBA", size, (0, 0, 0, 0))
    left = (size[0] - len(rows[0])) // 2
    top = 1 if size[1] == 8 else 4  # where the kanji of that cell stood
    ink = {(left + x, top + y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"}
    for x, y in ink:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                picture.putpixel((x + dx, y + dy), edge)
    for spot in ink:
        picture.putpixel(spot, INK)
    return picture


def main():
    for value, rows in enumerate(DIGITS):
        cell = FIRST + value
        size = gfxkit.sheet(NAME).picture(cell).size
        gfxkit.save(digit(rows.split(), size, WHITE if value else RED), GROUP, NAME, cell)
    print(len(DIGITS), "pictures")


if __name__ == "__main__":
    main()
