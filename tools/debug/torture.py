#!/usr/bin/env python3
"""Torture lines in the message box: every glyph, lines filled to the pixel, automatic pages, choices, codes.

    python -X utf8 tools/debug/torture.py [--out work/qa/torture]

Builds build/torture.nds (the English script plus the lines below) and shoots each line with view.py. Read the shots:
every character drawn, no line past the box, pages and choices complete."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import insert  # noqa: E402
import latin  # noqa: E402


def exact(line, chars="abcdefghijklmnopqrstuvwxyz"):
    """A one-word line of exactly `line` pixels, ending in a visible |."""
    out, size, i = "", 0, 0
    room = line - latin.text_width("|")
    while size + latin.width(chars[i % len(chars)]) <= room - 2:
        out += chars[i % len(chars)]
        size += latin.width(chars[i % len(chars)])
        i += 1
    while size < room:  # fill the rest with 2 px glyphs, then a 3 px one
        char = "i" if room - size != 3 else ","
        if latin.width(char) > room - size:
            raise ValueError(f"cannot fill {room - size} px")
        out, size = out + char, size + latin.width(char)
    return out + "|"


def lines():
    ascii_ = "".join(chr(c) for c in range(0x21, 0x7F) if chr(c) not in "[]")
    full = exact(insert.LINE)
    long = " ".join(["Kazami-san reads every file in the basement archive, and each one is stranger than the last."] * 5)
    choice = exact(insert.CHOICE)
    return {
        "ep0:2efc": f"{ascii_[:40]} {ascii_[40:72]} {ascii_[72:]}[n]“Quote” ‘one’ — café ♪ … a  double  space[p]",
        "ep0:34a0": f"{full}[n]{full}[n]{full}[n]{full}[p]",
        "ep0:3e70": long + "[p]",
        "ep0:60f8": "[name:0]-kun? Is that [name:1], or [name:0] [name:1]?[w]“Do you know each other, sir?”[p]",
        "ep0:b46c": f"{full}[n][choice:8f0a0000]{choice}[/choice][choice:900a0100]Ask why she never came to pick "
                    f"it up, though it may be none of my business[/choice][choice:910a0000]Say nothing[/choice][e]",
        "ep0:a6530": f"{full}[n]{full}[n]{full}[n]{full}[n][choice:640b0000]The victim can really use both arms, and "
                     f"has been hiding it[c:00d9:0800][/choice][choice:650b0000]There is a way to hang a body with "
                     f"one arm[c:00d9:0800][/choice][choice:660b0000]Yukino could not have done it"
                     f"[c:00d9:0800][/choice][e]",
        "ep0:7fb74": "What should I look at next?[n][choice:cd0a0000]Where the rope was bought[/choice][e]",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "torture"))
    a = ap.parse_args()
    py = [sys.executable, "-X", "utf8"]
    rom = str(ROOT / "build" / "torture.nds")
    texts = lines()
    sets = [arg for key, text in texts.items() for arg in ("--set", f"{key}={text}")]
    subprocess.run(py + [str(ROOT / "tools" / "marker.py"), "--only-set", *sets, "--out", rom], check=True)
    sys.exit(subprocess.call(py + [str(ROOT / "tools" / "debug" / "view.py"), *texts, "--rom", rom, "--out", a.out,
                                   "--block", "4"]))


if __name__ == "__main__":
    main()
