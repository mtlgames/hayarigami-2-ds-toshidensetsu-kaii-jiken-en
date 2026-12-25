#!/usr/bin/env python3
"""Phase 1 check: the claims in docs/re/ hold on the ROM in rom/. Exit 1 on the first broken one."""
import struct
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.lz10
import ndspy.rom

from scriptdat import decode, labels, walk
from unpack import walk as files

ROOT = Path(__file__).resolve().parents[1]
NOT_SCRIPT = ("Logic.dat", "OccultFile.dat", "Selecter.dat", "keyword.dat")


def check(ok, what):
    if not ok:
        sys.exit(f"recon check FAILED: {what}")


def main():
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROOT / "rom" / "hayarigami2.nds"))
    scripts = chars = jumps = 0
    for path, fid in files(rom.filenames):
        if not (path.startswith("dat/") and path.endswith(".dat")) or path.endswith(NOT_SCRIPT):
            continue
        d = ndspy.lz10.decompress(rom.files[fid])
        events = list(walk(d))
        commands = {e[1]: e for e in events if e[0] == "cmd"}
        ids = set()
        for label, off in labels(d):
            ids.add(label)
            if off in commands:  # episode1/3 carry one placeholder label that points into the header
                check(commands[off][2] == 1, f"{path}: label {label:x} is not on opcode 0001")
        check(sum(off not in commands for _, off in labels(d)) <= 1, f"{path}: labels off command boundaries")
        for e in events:
            if e[0] == "cmd" and e[2] == 0x65:
                check(struct.unpack_from("<I", e[3])[0] in ids, f"{path}: jump at {e[1]:x} to an unknown label")
                jumps += 1
            elif e[0] == "text":
                chars += len(decode(e[2]))
        scripts += 1
    check(scripts == 11 and chars > 1_000_000 and jumps > 3000, f"{scripts} scripts, {chars} chars, {jumps} jumps")
    arm9 = ndspy.codeCompression.decompress(rom.arm9)
    check("セーブを実行しますか？".encode("cp932") in arm9, "arm9 system prompt not found after BLZ decompression")
    for doc in ("script.md", "text-sources.md", "graphics.md"):
        check((ROOT / "docs" / "re" / doc).is_file(), f"docs/re/{doc} is missing")
    print(f"recon check ok: {scripts} scripts, {chars} characters, {jumps} jumps by label id")


if __name__ == "__main__":
    main()
