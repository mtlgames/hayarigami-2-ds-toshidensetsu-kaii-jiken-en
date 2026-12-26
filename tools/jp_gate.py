#!/usr/bin/env python3
"""Release gate: no Japanese left in the built text data.

    python -X utf8 tools/jp_gate.py [build/hayarigami2_en.nds]

The dump packs its files and arm9, so the skill's jp_left.py cannot read the ROM itself: this unpacks the build and the
dump and scans the decompressed text files (dat/*) and arm9 against the original ones. Graphics are not text: tools/gfx.py
check and the screen review cover them. Runs kept on purpose are listed in docs/jp_kept.txt, "file<TAB>offset<TAB>why"."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
from skill import SKILL  # noqa: E402

KEPT = ROOT / "docs" / "jp_kept.txt"


def reached(arm9, report):
    """The reported arm9 runs that the game can still show. English arm9 strings are moved out of their slots (the old
    bytes stay, unused), so a run counts only when a pointer word leads into its NUL-terminated string at or before it."""
    words = {struct.unpack_from("<I", arm9, i)[0] for i in range(0, len(arm9) - 3, 4)}
    for row in report.splitlines():
        if row.startswith("0x") and " spaced" not in row:
            at, length = int(row.split()[0], 16), int(row.split()[1].rstrip("B"))
            start = arm9.rfind(b"\0", 0, at) + 1
            if any(0x02000000 + x in words for x in range(start, at + length)):
                yield row


def main():
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else build.OUT
    new, old = build.Image(rom.read_bytes()), build.Image(build.ROM.read_bytes())
    kept = [line.split("\t") for line in KEPT.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")] if KEPT.exists() else []
    names = ["arm9"] + sorted(p for p in new.ids if p.startswith("dat/"))
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            a, b, known = Path(tmp, "new"), Path(tmp, "old"), Path(tmp, "known")
            a.write_bytes(new.arm9 if name == "arm9" else new.files[name])
            b.write_bytes(old.arm9 if name == "arm9" else old.files[name])
            known.write_text("".join(f"{row[1]}\n" for row in kept if row[0] == name), encoding="utf-8")
            done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/jp_left.py", str(a), "--orig", str(b),
                                   "--sjis", "--known", str(known), "--limit", "0"],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
            out = done.stdout.rstrip()
            if done.returncode and name == "arm9":
                out = "\n".join(reached(new.arm9, out))
            if done.returncode and out:
                bad += 1
                print(f"== {name}\n{out}")
    print(f"{len(names)} text files scanned, {bad} with Japanese left")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
