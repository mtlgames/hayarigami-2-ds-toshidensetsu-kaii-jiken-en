#!/usr/bin/env python3
"""Graphics text: read a g2d image as pictures, put redrawn pictures back into its own tiles and palette.

    python -X utf8 tools/gfx.py export NAME ..     -> work/gfx/jp/NAME.K.png (cell K as RGBA; 0 for a plain sheet)
    python -X utf8 tools/gfx.py check [NAME ..]    -> every gfx/out/**/NAME.K.png fits its image (what the build does)

The build calls apply(): it writes every gfx/out/<group>/NAME.K.png over cell K of g2d/NAME.txp. Same size as the
export, colours snapped to the palette the pixel already uses (a 4bpp sprite: its own 16), nothing else in the file
changes. Cells share tiles (a menu entry in two colours): two pictures that want different pixels in one tile are an
error, so redraw both alike."""
import argparse
import concurrent.futures
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import lz10  # noqa: E402
import ndsgfx  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "gfx" / "out"
JP = ROOT / "work" / "gfx" / "jp"


class Sheet:
    """One txp, decompressed. cells[k] is {(x, y): [pixel index, ..]} from the top sprite down, with its size."""

    def __init__(self, data):
        self.data = bytearray(data)
        self.at = {data[off:off + 4]: off for off in struct.unpack_from("<6I", data, 0)
                   if off != 0xFFFFFFFF and off + 16 <= len(data)}
        self.sec = ndsgfx.sections(data)
        self.px, self.bpp, self.linear, self.tw, self.th = ndsgfx.chars(self.sec[b"RGCN"])
        self.old = bytes(self.px)
        self.pal = ndsgfx.palette(self.sec[b"RLCN"])
        self.written = {}
        self.cells = list(self._cells()) if b"RECN" in self.sec else [self._plain()]

    def _plain(self):
        width = self.tw * 8 if self.tw not in (0, 0xFFFF) else 256
        height = -(-len(self.px) // width)
        where = {}
        for i in range(len(self.px)):
            if self.linear:
                x, y = i % width, i // width
            else:
                tile, inner = divmod(i, 64)
                x, y = tile % (width // 8) * 8 + inner % 8, tile // (width // 8) * 8 + inner // 8
            where[x, y] = [(i, 0)]
        return (width, height), where

    def _cells(self):
        ncer = self.sec[b"RECN"]
        count, attr, off, mapping = struct.unpack_from("<HHII", ncer, 0x18)
        base, stride = 0x18 + off, 16 if attr & 1 else 8
        for i in range(count):
            n, _, first = struct.unpack_from("<HHI", ncer, base + i * stride)
            where = {}
            for k in range(n):
                a0, a1, a2 = struct.unpack_from("<HHH", ncer, base + count * stride + first + 6 * k)
                if a0 >> 14 == 3:
                    continue
                w, h = ndsgfx.OBJ_SIZES[a0 >> 14][a1 >> 14]
                left, top = (a1 & 0x1FF ^ 0x100) - 0x100, (a0 & 0xFF ^ 0x80) - 0x80
                start = ((a2 & 0x3FF) << (mapping & 7)) * (64 if self.bpp == 4 else 32)
                bank = 0 if a0 & 0x2000 or self.bpp == 8 else (a2 >> 12) * 16
                flips = not a0 & 0x100
                for y in range(h):
                    for x in range(w):
                        at = y * w + x if self.linear else (y // 8 * (w // 8) + x // 8) * 64 + y % 8 * 8 + x % 8
                        if start + at < len(self.px):
                            dx = w - 1 - x if flips and a1 & 0x1000 else x
                            dy = h - 1 - y if flips and a1 & 0x2000 else y
                            where.setdefault((left + dx, top + dy), []).append((start + at, bank))
            if not where:
                yield (0, 0), {}
                continue
            x0, y0 = min(x for x, _ in where), min(y for _, y in where)
            size = max(x for x, _ in where) - x0 + 1, max(y for _, y in where) - y0 + 1
            yield size, {(x - x0, y - y0): v for (x, y), v in where.items()}

    def shown(self, spots):
        """RGBA of one place: the first sprite whose pixel is not 0."""
        for i, bank in spots:
            if self.old[i] or b"RECN" not in self.sec:
                return (*self.pal[(bank + self.old[i]) % len(self.pal)], 255)
        return 0, 0, 0, 0

    def picture(self, k):
        size, where = self.cells[k]
        im = Image.new("RGBA", size)
        for spot, spots in where.items():
            im.putpixel(spot, self.shown(spots))
        return im

    def nearest(self, wanted):
        """{(bank, rgb): palette index} for a set of them. Index 0 of a sprite is see-through, never a colour."""
        first = int(b"RECN" in self.sec)
        out = {}
        for bank in {b for b, _ in wanted}:
            colours = [rgb for b, rgb in wanted if b == bank]
            count = 16 if self.bpp == 4 else min(256, len(self.pal))
            pal = np.array([self.pal[(bank + c) % len(self.pal)] for c in range(first, count)])
            for at in range(0, len(colours), 2048):
                part = colours[at:at + 2048]
                far = ((np.array(part)[:, None] - pal[None]) ** 2).sum(2)
                out.update(((bank, rgb), int(c) + first) for rgb, c in zip(part, far.argmin(1)))
        return out

    def _set(self, i, value, spot):
        if self.written.setdefault(i, value) != value:
            raise ValueError(f"cell pixel {spot}: another picture already drew this shared tile differently")
        self.px[i] = value

    def put(self, k, im):
        """Write the picture over cell k: only pixels that differ from the original are touched."""
        size, where = self.cells[k]
        im = im.convert("RGBA")
        if im.size != size:
            raise ValueError(f"cell {k} is {size[0]}x{size[1]}, the picture {im.width}x{im.height}")
        new, inks = im.load(), []
        for y in range(size[1]):
            for x in range(size[0]):
                want, spots = new[x, y], where.get((x, y))
                want = want if want[3] >= 128 else (0, 0, 0, 0)
                if spots is None:
                    if want[3]:
                        raise ValueError(f"cell {k}: ({x}, {y}) is outside every sprite and cannot hold ink")
                elif want[3] == 0 and self.shown(spots)[3]:
                    for i, _ in spots:
                        self._set(i, 0, (x, y))
                elif want[3] and (*want[:3], 255) != self.shown(spots):
                    inks.append((*spots[0], want[:3], (x, y)))
        index = self.nearest({(bank, rgb) for _, bank, rgb, _ in inks})
        for i, bank, rgb, spot in inks:
            self._set(i, index[bank, rgb], spot)

    def bytes(self):
        head = self.at[b"RGCN"] + 0x18 + struct.unpack_from("<I", self.sec[b"RGCN"], 0x2C)[0]
        raw = self.px if self.bpp == 8 else bytes(a | b << 4 for a, b in zip(self.px[::2], self.px[1::2]))
        self.data[head:head + len(raw)] = raw
        return bytes(self.data)


def art():
    """{image name: {cell: picture path}} of every redrawn picture."""
    out = {}
    for path in sorted(ART.rglob("*.png")):
        m = re.fullmatch(r"(\w+)\.(\d+)\.png", path.name)
        if not m:
            raise ValueError(f"{path}: name it IMAGE.CELL.png")
        if int(m[2]) in out.setdefault(m[1], {}):
            raise ValueError(f"{path}: drawn twice")
        out[m[1]][int(m[2])] = path
    return out


def load(files, name):
    return Sheet(ndsgfx.decompress(files[f"g2d/{name}.txp"]))


def redraw(job):
    """The unpacked txp with its pictures in; a job is (packed or unpacked txp, {cell: path})."""
    data, cells = job
    sheet = Sheet(ndsgfx.decompress(data))
    for k, path in cells.items():
        try:
            sheet.put(k, Image.open(path))
        except (ValueError, IndexError) as e:
            raise ValueError(f"{path.relative_to(ROOT)}: {e}") from None
    return sheet.bytes()


def apply(image, only=()):
    """Write the redrawn pictures into image.files; returns how many images changed."""
    todo = {f"g2d/{name}.txp": cells for name, cells in art().items() if not only or name in only}
    jobs = [(image.files[path], cells) for path, cells in todo.items()]
    if len(jobs) > 8:
        with concurrent.futures.ProcessPoolExecutor() as pool:
            done = list(pool.map(redraw, jobs, chunksize=4))
    else:
        done = [redraw(job) for job in jobs]
    for path, data in zip(todo, done):
        # the few RLE files come back as LZ10: the game reads the kind from the first byte
        image.files[path] = data if path in image.packed else lz10.compress(data)
    return len(todo)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["export", "check"])
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    import build  # here: the build imports this module
    image = build.Image(build.ROM.read_bytes())
    if a.what == "check":
        print(f"{apply(image, a.names)} redrawn images fit")
        return
    JP.mkdir(parents=True, exist_ok=True)
    for name in a.names:
        sheet = load(image.files, name)
        for k in range(len(sheet.cells)):
            if sheet.cells[k][1]:
                sheet.picture(k).save(JP / f"{name}.{k}.png")
        print(name, f"{sheet.bpp}bpp", *(f"{k}:{w}x{h}" for k, ((w, h), _) in enumerate(sheet.cells)))


if __name__ == "__main__":
    main()
