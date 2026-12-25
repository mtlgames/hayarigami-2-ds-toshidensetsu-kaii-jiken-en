#!/usr/bin/env python3
"""build.py: unpack the dump, apply the edits, repack -> build/hayarigami2_en.nds.

    python -X utf8 tools/build.py                # build
    python -X utf8 tools/build.py --recompress   # recompress every packed blob, edited or not (slow path check)

A blob whose unpacked content is unchanged keeps the dump's bytes, so a build with no edits is the dump."""
import argparse
import concurrent.futures
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.lz10
import ndspy.rom

import check_rom
import lz10
import ndsrom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "hayarigami2.nds"
OUT = ROOT / "build" / "hayarigami2_en.nds"
STATIC_END = 0xBB4  # arm9 module params: end address of the compressed image (0x02000000 + its length)


def walk(folder, prefix=""):
    """(NitroFS path, file id) for every file."""
    for name in folder.files:
        yield prefix + name, folder.idOf(name)
    for name, sub in folder.folders:
        yield from walk(sub, prefix + name + "/")


def is_packed(path, data):
    """LZ10 blobs. Huffman and RLE graphics have their own type bytes and stay as they are."""
    return data[:1] == b"\x10" and not path.endswith(".sdat")


class Image:
    """The dump, unpacked: `files` (NitroFS path -> unpacked bytes) and `arm9` (decompressed). Edit, then pack()."""

    def __init__(self, orig):
        self.orig = orig
        self.rom = ndspy.rom.NintendoDSRom(orig)
        self.ids = dict(walk(self.rom.filenames))
        self.packed = {path for path, fid in self.ids.items() if is_packed(path, self.rom.files[fid])}
        self.files = {path: ndspy.lz10.decompress(self.rom.files[fid]) if path in self.packed
                      else bytes(self.rom.files[fid]) for path, fid in self.ids.items()}
        self.arm9 = bytes(ndspy.codeCompression.decompress(self.rom.arm9))
        self._files = dict(self.files)
        self._arm9 = self.arm9

    def pack(self, recompress=False):
        """The ROM image with the edits in. recompress: rebuild every compressed blob, not only the edited ones."""
        rom = ndspy.rom.NintendoDSRom(self.orig)
        todo = [p for p in self.packed if recompress or self.files[p] != self._files[p]]
        if len(todo) > 8:
            with concurrent.futures.ProcessPoolExecutor() as pool:
                blobs = list(pool.map(lz10.compress, [self.files[p] for p in todo], chunksize=4))
        else:
            blobs = [lz10.compress(self.files[p]) for p in todo]
        for path, blob in zip(todo, blobs):
            rom.files[self.ids[path]] = blob
        for path, data in self.files.items():
            if path not in self.packed and data != self._files[path]:
                rom.files[self.ids[path]] = data
        if recompress or self.arm9 != self._arm9:
            rom.arm9 = pack_arm9(self.arm9)
        return ndsrom.save(rom, self.orig)


def pack_arm9(raw):
    """BLZ-compress arm9 and point its module params at the new end. ndspy's output is not the dump's in one
    footer byte; it decompresses the same."""
    out = bytearray(ndspy.codeCompression.compress(raw, isArm9=True))
    struct.pack_into("<I", out, STATIC_END, 0x02000000 + len(out))
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--recompress", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    check_rom.check()
    image = Image(ROM.read_bytes())
    data = image.pack(a.recompress)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_bytes(data)
    print(f"{a.out} {len(data)} bytes, {'identical to the dump' if data == image.orig else 'differs from the dump'}")


if __name__ == "__main__":
    sys.exit(main())
