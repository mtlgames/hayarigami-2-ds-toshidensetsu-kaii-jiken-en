#!/usr/bin/env python3
"""Write tools/debug/scenes.tsv from the scripts in the ROM: every chapter, ending, logic diagram, credits and menu.

    python -X utf8 tools/debug/scenes.py

Labels group by thousands into chapters (episode0: 10xxx..19xxx). 6101-6180 are the credit subroutines every file
carries; endings are the labels ending in 990 or higher. Needs work/unpack (tools/unpack.py)."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from scriptdat import labels, walk  # noqa: E402

FILES = {"op": "opening", "ep0": "episode0", "ep1": "episode1", "ep2": "episode2", "ep3": "episode3",
         "kagome": "ex_kagome", "kogure": "ex_kogure", "yuuka": "ex_yuuka", "domyouji": "ex_domyouji",
         "new": "ex_newstory", "sukima": "sukima"}
CREDITS = ["ep3_6001", "new_7000"]  # the labels that start the staff roll
FRAMES = 2800
# long silent intros, still black at 2800; the diagram of ep0_17811 ends in a fade at 2800
LONG = {"kagome_64432": 4500, "ep2_38412": 4500, "ep0_17811": 2600}
SWAP = {"ep2_38411": "ep2_38412"}  # 38411 only sets the board up and stays black; 38412 draws it


def scenes():
    out = []
    for key, name in FILES.items():
        d = (ROOT / "work" / "unpack" / "dat" / f"{name}.dat").read_bytes()
        lab = {i: o for i, o in labels(d) if o}
        chapters = {}
        for i in sorted(lab):
            if key == "op" and i < 100 or key == "sukima" and i < 1000:
                out.append(f"{key}_{i}")
            elif 10000 <= i:
                chapters.setdefault(i // 1000, i)
                if i % 1000 >= 990:
                    out.append(f"{key}_{i}")
        out += [f"{key}_{i}" for i in chapters.values()]
        # first label whose code holds a logic-diagram slot (opcode 0579)
        slots = [e[1] for e in walk(d) if e[0] == "cmd" and e[2] == 0x579]
        if slots:
            before = [(o, i) for i, o in lab.items() if o <= slots[0]]
            out.append(f"{key}_{max(before)[1]}")
    out += CREDITS
    seen = dict.fromkeys(SWAP.get(name, name) for name in out)
    return list(seen)


def menu_names():
    text = (ROOT / "tools" / "debug" / "warp.lua").read_text(encoding="utf-8")
    block = text.split("local MENUS = {", 1)[1].split("\n}", 1)[0]
    return [line.split("=")[0].strip() for line in block.splitlines() if "base =" in line]


def main():
    rows = ["# scene<TAB>proof<TAB>frames. Written by tools/debug/scenes.py; 0=01 is warp.lua's virtual proof."]
    for name in scenes():
        rows.append(f"{name}\t0=01\t{LONG.get(name, FRAMES)}")
    for name in menu_names():
        frames = 4200 if name.startswith("menu") or name in ("shortcut", "backlog") else 2400
        rows.append(f"{name}\t0=01\t{600 if name == 'title' else frames}")  # title: the press-start screen
    (ROOT / "tools" / "debug" / "scenes.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows) - 1} scenes")


if __name__ == "__main__":
    main()
