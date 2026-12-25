#!/usr/bin/env python3
"""Who is on screen, and which chapter, for every scenario message: context for translators and reviewers.

    python -X utf8 tools/stage.py read [--size 90000]   work/read/<key>_NN.txt: the script as plain reading text

The game draws no speaker names. Command 0899 N puts picture ciN on the top screen (portraits are below 1000) and 08A6
clears it, so the portrait is a hint: usually the speaker or the person the narrator is talking to. Needs the ROM."""
import argparse
import bisect
import functools
import re
import struct
from pathlib import Path

import textfmt
from scriptdat import labels, walk

ROOT = Path(__file__).resolve().parents[1]
# ci number -> glossary name; matched by eye against the name plates (g2d/lp*.txp), 2026-12-26
PORTRAITS = {
    1: "Kogure (disguised)", 2: "Kogure", 3: "Kogure", 46: "Kogure", 47: "Kogure", 51: "Kogure",
    5: "Kagome", 6: "Kagome", 52: "Kagome", 10: "Yuuka", 11: "Yuuka", 15: "Suimei", 16: "Suimei", 53: "Suimei",
    20: "Hitomi", 21: "Hitomi", 25: "Indou", 30: "Sasaki", 335: "Sasaki", 35: "Ochiai", 36: "Ochiai",
    40: "Kazami", 50: "Kazami", 45: "Doumyouji", 100: "Yukino", 101: "Yukino", 105: "Shizue Koseki",
    110: "Kazuko Koseki", 115: "Imamura", 120: "Kikokuji priest", 200: "Mai", 201: "Mai/Wakana?", 202: "Mai/Wakana?",
    205: "girl (past)", 206: "girl (past)", 207: "girl (past)", 210: "Soga", 215: "Nogami", 220: "Atsushi Miyamoto",
    225: "Kusakabe", 305: "Saeki", 310: "Hatsushiba", 315: "Seto", 320: "woman in black", 325: "Andou",
    330: "Iwanaga", 400: "Kakizaki", 405: "Tani", 410: "Nanahara", 415: "Aoyama", 420: "Ootori", 425: "Oonohara",
    430: "Fukui", 435: "Nireeda", 500: "Chizuru", 505: "Chizuru", 510: "grandmother", 515: "woman of the fire",
    520: "old woman", 600: "Misono", 601: "Misono", 602: "Misono", 605: "unknown man", 700: "Hosaka"}


@functools.cache
def script(key):
    """textfmt.Script of the original dump."""
    import build
    return textfmt.Script(build.Image(build.ROM.read_bytes()).files[f"dat/{textfmt.SCRIPTS[key]}.dat"], key)


@functools.cache
def scan(key):
    """{message id: (label id it belongs to, portrait on screen when it starts, text y)} of one script file."""
    source = script(key)
    ids = {int(e.id.split(":")[1], 16): e.id for e in source.entries}
    starts = sorted((offset, label) for label, offset in labels(source.data) if offset > 8)
    offsets = [offset for offset, _ in starts]
    out, shown = {}, ""
    for event in walk(source.data):
        if event[0] != "cmd":
            continue
        offset, op, args = event[1:]
        if op == 0x08A6:
            shown = ""
        elif op == 0x0899:
            number = struct.unpack_from("<H", args)[0]
            shown = PORTRAITS.get(number, "" if number < 1000 else shown)
        if offset in ids:
            i = bisect.bisect_right(offsets, offset) - 1
            y = struct.unpack_from("<H", args, 2)[0] if op == 0x0003 else 0
            out[ids[offset]] = (starts[i][1] if i >= 0 else 0, shown, y)
    return out


def info(ident):
    """(label, portrait, y) of an entry id; (0, "", 0) for text outside the scenario."""
    key = ident.split(":")[0]
    return scan(key).get(ident, (0, "", 0)) if key in textfmt.SCRIPTS else (0, "", 0)


def plain(jp):
    """The Japanese as reading text: no effects, no ruby, no line breaks."""
    jp = re.sub(r"\[choice:[^\]]*\]", " <choice> ", jp).replace("[/choice]", "").replace("[w]", " / ")
    jp = jp.replace("[name:0]", "<surname>").replace("[name:1]", "<given>")
    jp = re.sub(r"\[var:([^\]]*)\]", lambda m: f"<{keyword(m[1])}>", jp)
    return re.sub(r"\[[^\]]*\]", "", jp).strip()


@functools.cache
def keywords():
    """{keyword id: entry id} and {keyword id: Japanese}."""
    import build
    path, parse = textfmt.DATA["keyword"]
    source = parse(build.Image(build.ROM.read_bytes()).files[path])
    jp = {e.id: e.jp for e in source.entries}
    ids = {row[0] & 0xFFFF: f"keyword:{i}:word" for i, row in enumerate(source.rows)}
    return ids, {n: jp[k] for n, k in ids.items() if k in jp}


def keyword(arg):
    """The Japanese word a [var:XXXX] code draws."""
    return keywords()[1].get(struct.unpack("<H", bytes.fromhex(arg))[0], "?")


def reading(size):
    out = ROOT / "work" / "read"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.txt"):
        old.unlink()
    for key in textfmt.SCRIPTS:
        parts, text, count, before, face = [], [], 0, None, None
        for entry in script(key).entries:
            label, shown, _ = info(entry.id)
            if label != before:
                if count > size and label // 1000 != (before or 0) // 1000:
                    parts.append(text)
                    text, count, face = [], 0, None
                text.append(f"## label {label} ({entry.id})")
                before = label
            if shown != face:
                text.append(f"@{shown or 'nobody'}")
                face = shown
            line = plain(entry.jp)
            text.append(line)
            count += len(line)
        for n, part in enumerate(parts + [text], 1):
            path = out / f"{key}_{n:02d}.txt"
            path.write_text("\n".join(part) + "\n## END\n", encoding="utf-8", newline="\n")
            print(f"{path.name}: {len(part)} lines, {sum(map(len, part))} characters")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["read"])
    ap.add_argument("--size", type=int, default=90000)
    reading(ap.parse_args().size)
