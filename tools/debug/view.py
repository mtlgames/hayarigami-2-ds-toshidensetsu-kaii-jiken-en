#!/usr/bin/env python3
"""String viewer: draw any script message in the game's own box and shoot it.

    python -X utf8 tools/debug/view.py ep0:198bc ep0:19908 [--rom build/x.nds] [--out work/qa/view]
    python -X utf8 tools/debug/view.py --file ep0 --from 0x19800 --to 0x1a000

A string id is "<file key>:<hex offset of its message-start command (0003) in the unpacked script>". Any offset
inside a message is accepted and mapped to its start. Shots: OUT/<file>_<first id>/vNNNN.png plus ids.tsv; one
emulator per block of --block messages of one file."""
import argparse
import bisect
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from scenes import FILES  # noqa: E402  (tools/debug is sys.path[0])
from scriptdat import labels, walk  # noqa: E402
from skill import SKILL  # noqa: E402


def messages(key):
    """Offsets of every 0003 command of a script file, and its first chapter label."""
    d = (ROOT / "work" / "unpack" / "dat" / f"{FILES[key]}.dat").read_bytes()
    found = [e[1] for e in walk(d) if e[0] == "cmd" and e[2] == 3]
    lab = sorted(i for i, o in labels(d) if o and not 5000 <= i < 7000)
    return found, lab[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--file", choices=list(FILES))
    ap.add_argument("--from", dest="lo", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda s: int(s, 0), default=1 << 30)
    ap.add_argument("--rom", default=str(ROOT / "rom" / "hayarigami2.nds"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "view"))
    ap.add_argument("--block", type=int, default=50)
    a = ap.parse_args()
    wanted = {}
    for ident in a.ids:
        key, off = ident.split(":")
        found, _ = messages(key)
        i = bisect.bisect(found, int(off, 16)) - 1
        if i < 0:
            sys.exit(f"{ident}: before the first message")
        wanted.setdefault(key, []).append(found[i])
    if a.file:
        wanted.setdefault(a.file, []).extend(o for o in messages(a.file)[0] if a.lo <= o < a.hi)
    if not wanted:
        ap.error("no ids")
    failed = 0
    for key, offs in wanted.items():
        _, label = messages(key)
        for i in range(0, len(offs), a.block):
            block = offs[i:i + a.block]
            out = Path(a.out) / f"{key}_{block[0]:x}"
            out.mkdir(parents=True, exist_ok=True)
            (out / "ids.tsv").write_text("".join(f"v{n:04d}.png\t{key}:{o:x}\n" for n, o in enumerate(block, 1)),
                                         encoding="utf-8")
            view = ",".join(f"{key}:{o:x}" for o in block)
            rc = subprocess.call([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", a.rom, "--out", str(out),
                                  "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
                                  "--var", f"SCENE='{key}_{label}'", "--var", f"VIEW='{view}'",
                                  "--frames", str(2600 + 240 * len(block) + 40), "--smoke"])
            failed += rc != 0
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
