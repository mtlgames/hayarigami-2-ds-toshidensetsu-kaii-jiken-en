#!/usr/bin/env python3
"""Draw the 200 database headers (g2d/oftx0001-0200): the English title of script/occult.tsv on the header's own art.

    python -X utf8 tools/gfx_terms.py [N ..] [--font fonts/X.ttf] [--out gfx/out/terms]
    python -X utf8 tools/gfx_terms.py --check     (after a title changed: which pictures are stale)

The Japanese title and its kana reading come off (clean paper, inpainted artwork); English needs no reading line, so
the strip under the rule stays empty. One letter is red, at the place of the red character in the original."""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import build  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402

ROOT = gfx.ROOT
FONT = ROOT / "fonts" / "OldStandard-Bold.ttf"
TITLE = slice(5, 32)  # rows of the title, above the rule
READING = slice(36, 54)  # rows of the kana reading
MIDDLE, WIDEST = 128, 226
WRITING = {78: 50}  # header: first column of red writing in its photo that says the title too, and comes off with it


def titles():
    return {int(r["id"].split(":")[1]): (r["jp"], r["en"]) for r in extract.read("occult") if r["box"] == "occult_title"}


def ink(rgb, jp):
    """Mask of the Japanese lettering with its shadow."""
    a = rgb.astype(int)
    white = a.min(2) > 190
    red = (a[..., 0] - a[..., 1] > 45) & (a[..., 1] < 70)
    mask = np.zeros(white.shape, np.uint8)
    half = len(jp) * 7 + 8
    x = slice(max(MIDDLE - half, 30), MIDDLE + half)
    mask[TITLE, x] = (white | red)[TITLE, x]
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    mask[:TITLE.start - 2] = mask[TITLE.stop:] = 0
    mask[READING, 60:200] = 1
    return mask


def writing(rgb, first):
    """Mask of the red writing in a header's photo, from column `first` on."""
    a = rgb.astype(int)
    mask = (a[..., 0] - a[..., 1] > 28).astype(np.uint8)
    mask[:, :first] = mask[TITLE.stop:] = 0
    return cv2.dilate(mask, np.ones((3, 3), np.uint8))


def has_art(rgb, plain):
    return np.abs(rgb[2:30, 205:250].astype(int) - plain[2:30, 205:250]).mean() > 12


def paper(pictures, jp):
    """The header without title or art: at each place the median of the plain headers whose lettering misses it."""
    middle = np.median(np.stack(list(pictures.values())), 0)
    plain = {n: p for n, p in pictures.items() if not has_art(p, middle)}
    stack = np.stack(list(plain.values())).astype(float)
    masks = np.stack([ink(p, jp[n]) for n, p in plain.items()])
    masks[:, READING, 60:200] = [np.abs(p[READING, 60:200].astype(int) - 150).max(2) > 60 for p in plain.values()]
    for m in masks:
        m[READING, 60:200] = cv2.dilate(m[READING, 60:200], np.ones((5, 5), np.uint8))
    stack[masks.astype(bool)] = np.nan
    seen = (~np.isnan(stack[..., 0])).sum(0)
    stack[:, seen == 0] = 0
    out = np.nanmedian(stack, 0).astype(np.uint8)
    hole = (seen < 3).astype(np.uint8)
    return cv2.inpaint(out, hole, 3, cv2.INPAINT_TELEA), middle


def red_place(rgb, jp):
    """Where along the title (0..1) the red character stands, None without one."""
    a = rgb.astype(int)[TITLE]
    half = len(jp) * 7 + 4
    red = (a[..., 0] - a[..., 1] > 60) & (a[..., 1] < 50)
    columns = np.nonzero(red[:, max(MIDDLE - half, 0):MIDDLE + half])[1]
    return float(np.median(columns)) / (2 * half) if len(columns) > 12 else None


def letter(picture, text, font, place):
    """The title centred over the picture: white with a black edge and a soft shadow, the letter at `place` red."""
    size = 20
    while True:
        face = ImageFont.truetype(str(font), size)
        width = face.getlength(text)
        if width <= WIDEST or size == 11:
            break
        size -= 1
    x, y = round(MIDDLE - width / 2), 26
    shadow = Image.new("L", picture.size, 0)
    ImageDraw.Draw(shadow).text((x, y), text, 255, face, "ls", stroke_width=2)
    shadow = shadow.filter(ImageFilter.GaussianBlur(2)).point(lambda v: min(v, 215))
    picture.paste((10, 8, 8), mask=shadow)
    draw = ImageDraw.Draw(picture)
    draw.text((x, y), text, (245, 245, 240), face, "ls", stroke_width=1, stroke_fill=(12, 10, 10))
    if place is not None:
        letters = [i for i, c in enumerate(text) if c.isalnum()]
        at = min(letters, key=lambda i: abs(face.getlength(text[:i] + text[i] * 1) - place * width))
        cx = x + face.getlength(text[:at])
        draw.text((cx, y), text[at], (200, 24, 22), face, "ls", stroke_width=1, stroke_fill=(12, 10, 10))
        for i in (at - 1, at + 1):  # the red letter's edge must not eat its neighbours
            if 0 <= i < len(text):
                draw.text((x + face.getlength(text[:i]), y), text[i], (245, 245, 240), face, "ls")
    return picture


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("numbers", nargs="*", type=int)
    ap.add_argument("--font", type=Path, default=FONT)
    ap.add_argument("--out", type=Path, default=gfx.ART / "terms")
    ap.add_argument("--check", action="store_true", help="draw nothing: fail when a stored header is not its title's")
    a = ap.parse_args()
    stale = []
    image, text = build.Image(build.ROM.read_bytes()), titles()
    pictures = {n: np.array(gfx.load(image.files, f"oftx{n:04d}").picture(0).convert("RGB")) for n in text}
    clean, middle = paper(pictures, {n: jp for n, (jp, _) in text.items()})
    a.out.mkdir(parents=True, exist_ok=True)
    for n in a.numbers or sorted(text):
        (jp, en), src = text[n], pictures[n]
        if has_art(src, middle):
            mask = ink(src, jp) | (writing(src, WRITING[n]) if n in WRITING else 0)
            out = cv2.inpaint(src, mask, 4, cv2.INPAINT_TELEA)
            out[33:] = clean[33:]
        else:
            out = clean.copy()
        picture, path = letter(Image.fromarray(out), en, a.font, red_place(src, jp)), a.out / f"oftx{n:04d}.0.png"
        if not a.check:
            picture.save(path)
        elif not path.exists() or (np.array(Image.open(path).convert("RGB")) != np.array(picture.convert("RGB"))).any():
            stale.append(f"{path.name} ({en})")
    if stale:
        sys.exit(f"{len(stale)} headers do not show the title in script/occult.tsv: {', '.join(stale[:9])}")
    print(f"{len(a.numbers or text)} headers -> {a.out}")


if __name__ == "__main__":
    main()
