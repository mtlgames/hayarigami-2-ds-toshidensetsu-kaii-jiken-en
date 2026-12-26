#!/usr/bin/env python3
"""Show every logic topic, portrait note and keyword of the English build in its own box and compare the picture with
the text, glyph by glyph (textqa.py does the messages).

    python -X utf8 tools/debug/menuqa.py [topic] [profile] [keyword] [--rom build/hayarigami2_en.nds] [--jobs 4]

One board is opened (ep0) and each string is written over the one the cursor is about to draw, in the loaded file, so the
game itself draws it. Writes work/qa/menus/: shown_<kind>.txt (id, text seen), bad.tsv (id, reason, shot), the shots of the bad ones
and of every 25th."""
import argparse
import concurrent.futures
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import textfmt  # noqa: E402
import textqa  # noqa: E402  (tools/debug is sys.path[0])
import tour  # noqa: E402
from measure import BOARD  # noqa: E402
from skill import SKILL  # noqa: E402

ROM, OUT = ROOT / "build" / "hayarigami2_en.nds", ROOT / "work" / "qa" / "menus"
OPEN = {"topic": BOARD + "-:30;y:6;-:150;a:6;-:200;", "profile": BOARD + "-:30;y:6;-:150;y:6;-:150;a:6;-:150;",
        "keyword": BOARD + "-:30;y:6;-:150;a:6;-:200;", "sound": "-:60;", "article": "-:60;"}
FIRST = "The neighbor took Keiichi Kasuga gambling"  # the topic under the first keyword of the list that opens
WORDS = ("gambling", "suicide", "ghost", "rumor")  # that list
LIT = (130, 160, 190)  # brightness of the letters; the boxes are see-through, and the paper behind some is bright
RUN = 210  # topics in one emulator run
HOLD = 22  # frames of Down between two shots of an article: under five lines
SCENE = {"sound": "title_sound", "article": "menu_db"}
ROWS, ARTICLE_LEFT, SHELF = 5, 10, 10 # lines of a database article on screen, their x, articles in one run
DRAWN = 0.97 # share of a line's pixels that must be lit


def stored(image):
    """{id: (offset in this build's Logic.dat, stored bytes)} of every topic slot and every note's record."""
    dump = textfmt.Logic(build.Image(build.ROM.read_bytes()).files["dat/Logic.dat"])
    here = textfmt.Logic.__new__(textfmt.Logic)  # the build's file: same records in the same order, English inside
    here.data = image.files["dat/Logic.dat"]
    out = {}
    pairs = zip(textfmt.section_pairs(dump.data), textfmt.section_pairs(here.data))
    for (_, a), (_, b) in pairs:
        first = struct.unpack_from("<I", dump.data, a + 16)[0]
        for i in range((first - a - 16) // 4):
            old, new = struct.unpack_from("<I", dump.data, a + 16 + 4 * i)[0], struct.unpack_from("<I", here.data, b + 16 + 4 * i)[0]
            if old:
                out[old] = new
    return dump, here.data, out


def as_drawn(text):
    """An article's stored text as the screen shows it: the player's names in place of their marks, é for its code."""
    for mark, name in zip(insert.NAME_MARKS, ("0", "1")):
        text = text.replace(mark, textqa.NAMES[name])
    return text.replace("§", "é")


def lines_of(box, text):
    if box == "logic_topic":
        return text.split("#")
    return insert.profile(text, "[n]" * 4).split("[n]") if box == "logic_profile" else [text]


def found(shot, lines, x, rows, slack=2, top=192):
    """"" when each line stands at x (slack: px either way), one under the other, within these rows."""
    light = np.asarray(Image.open(shot).convert("RGB")).max(axis=2)[top:top + 192]
    reasons = [match(light >= level, lines, x, rows, slack) for level in LIT]
    return "" if "" in reasons else reasons[0]


def match(lit, lines, x, rows, slack):
    at = rows[0]
    for line in lines:
        if not line.strip():
            at += 12
            continue
        until = rows[1] if slack > 2 else min(at + 26, rows[1])
        best = max(((*textqa.drawn(lit, [(0, line)], x + dx, y), y) for y in range(at, until)
                    for dx in range(-slack, slack + 1)), key=lambda b: b[0] - b[1])
        if best[0] < DRAWN or best[1] > 0.2:
            return f"{best[0]:.0%} of its letters, {best[1]:.0%} lit around them: {line}"
        at = best[2] + 10
    return ""


def article(shots, lines):
    """"" when every shot of a scrolled article shows five lines in a row of it and no line is left unseen."""
    seen, shift = {i for i, line in enumerate(lines) if not line.strip()}, None
    for shot in shots:
        light = np.asarray(Image.open(shot).convert("RGB")).max(axis=2)[192:384]
        here = None
        for lit in (light >= level for level in LIT):
            for y in range(70, 75) if shift is None else (shift,):
                for first in range(max(1, len(lines) - ROWS + 1)):
                    if all(stands(lit, line, y + 20 * row) for row, line in enumerate(lines[first:first + ROWS])):
                        here, shift = first, y
                        break
                if here is not None:
                    break
            if here is not None:
                break
        if here is None:
            return f"{shot.name} does not show five lines of this article"
        seen |= set(range(here, here + ROWS))
    missing = [line for i, line in enumerate(lines) if i not in seen]
    return f"{len(missing)} lines not scrolled to, first: {missing[0]}" if missing else ""


def opened(shot, texts):
    """The id of the article whose first five lines this shot shows: the shelves are not in the order of the ids."""
    return next((ident for ident, lines in texts.items() if not article([shot], lines[:ROWS])), None)


def stands(lit, line, y):
    if not line.strip():
        return True
    letters, around = textqa.drawn(lit, [(0, line.rstrip())], ARTICLE_LEFT, y)
    return letters >= DRAWN and around <= 0.2


def main():
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kinds", nargs="*", default=[])
    ap.add_argument("--rom", type=Path, default=ROM)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, help="only the first N strings of a kind")
    a = ap.parse_args()
    kinds = a.kinds or list(OPEN)
    image = build.Image(a.rom.read_bytes())
    dump, data, moved = stored(image)
    english = {r["id"]: (r["box"], r["en"]) for name in ("logic", "keyword") for r in extract.read(name)}
    jobs, articles = [], {}

    def cut(kind, steps, size):
        steps = steps[:a.limit]
        jobs.extend((kind, i // size, steps[i:i + size]) for i in range(0, len(steps), size))

    # topics: two neighbours in the open list take turns, each written before the cursor comes back to it
    slots = sorted({at for at in range(len(data)) if data.startswith(textfmt.xor(FIRST.encode()) + b"\0", at)})
    topics = [(i, t) for i, (box, t) in english.items() if box == "logic_topic"]
    if "topic" in kinds:
        steps = []
        for n, (ident, text) in enumerate(topics):
            raw = textfmt.field(textfmt.xor(insert.fit("logic_topic", text, "").encode("cp932")), 46)
            n %= RUN  # each run starts above the first of the two
            pokes = ",".join(f"L{at + 0x30 * (n % 2):x}={raw.hex()}" for at in slots)
            steps.append((ident, text, pokes, "up:5;-:16" if n and n % 2 == 0 else "down:5;-:16"))
        cut("topic", steps, RUN)
    if "profile" in kinds:
        # notes: every portrait of this board (the first two sections are its) is pointed at the note to show
        notes = {struct.pack("<I", moved[int(i.split(":")[1], 16)]) for i, (box, _) in english.items()
                 if box == "logic_profile"}
        words = []
        for _, at in textfmt.section_pairs(data)[:2]:
            first = struct.unpack_from("<I", data, at + 16)[0]
            words += [w for w in range(at + 16, first, 4) if data[w:w + 4] in notes]
        steps = []
        for ident, (box, text) in english.items():
            if box == "logic_profile":
                target = struct.pack("<I", moved[int(ident.split(":")[1], 16)]).hex()
                steps.append((ident, text, ",".join(f"L{at:x}={target}" for at in words), "r:5;-:70"))
        cut("profile", steps, 64)
    if "keyword" in kinds:
        table = image.files["dat/keyword.dat"]
        rows = [struct.unpack_from("<7I", table, 4 + 28 * i) for i in range(struct.unpack_from("<I", table)[0])]
        name = [textfmt.cstr(table, row[1]).decode("cp932", "replace") for row in rows]
        homes = [[i for i, word in enumerate(name) if word == w] for w in WORDS]
        idents = [i for i, (box, _) in english.items() if box == "keyword"]
        steps = []
        for n in range(0, len(idents), 4):
            group, pokes = idents[n:n + 4], []
            for home, ident in zip(homes, group):
                row = rows[int(ident.split(":")[1])]
                pokes += [f"K{4 + 28 * i:x}={struct.pack('<I', rows[i][0] & 0xFFFF | row[0] & 0xFFFF0000).hex()}"
                          f",K{8 + 28 * i:x}={struct.pack('<I', row[1]).hex()}" for i in home]
            steps.append((" ".join(group), [english[i][1] for i in group], ",".join(pokes), "b:5;-:60;a:5;-:80"))
        cut("keyword", steps, 27)

    if "sound" in kinds:
        first, _, width, _, _ = textfmt.SOUND_TABLES[0]  # every title in turn on the first track, which is unlocked
        steps = []
        for row in extract.read("arm9"):
            if row["box"] == "sound_title":
                english[row["id"]] = (row["box"], row["en"])
                raw = textfmt.field(insert.fit("sound_title", row["en"], "").encode("cp932"), width)
                steps.append((row["id"], row["en"], f"A{first:x}={raw.hex()}", "down:5;-:30;up:5;-:30"))
        cut("sound", steps, 40)

    if "article" in kinds:  # nothing is written here: each article is opened from its shelf and scrolled to its end
        for row in extract.read("occult"):
            if row["box"] == "occult_body":
                english[row["id"]] = (row["box"], row["en"])
                articles[row["id"]] = as_drawn(insert.fit("occult_body", row["en"], "")).split("[n]")
        # which article a file number opens is only known from its picture, so all are scrolled as far as the longest;
        # Down at the end does nothing
        down = (max(map(len, articles.values())) - ROWS) // 2 + 4
        for first in range(0, min(tour.FILES, a.limit or tour.FILES), SHELF):
            steps = [("", "", "", tour.goto_file(first))]
            for n in range(first, first + SHELF):
                steps.append((f"file {n + 1}", "", "", "a:6;-:150"))
                steps += [(f"file {n + 1}", "", "", f"down:{HOLD};-:6")] * down
                steps.append(("", "", "", "b:6;-:130;" + tour.next_file(n)))
            jobs.append(("article", first, steps))

    for kind in kinds:
        for old in OUT.glob(f"{kind}_*"):
            shutil.rmtree(old)
    start = time.time()

    def go(job):
        kind, part, steps = job
        out = OUT / f"{kind}_{part}"
        out.mkdir(parents=True)
        (out / "steps.txt").write_text("".join(f"{pokes}|{keys}|s{n:04d}\n" for n, (_, _, pokes, keys) in enumerate(steps)),
                                       encoding="ascii")
        done = subprocess.run(
            [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(a.rom), "--out", str(out), "--script",
             str(ROOT / "tools" / "debug" / "warp.lua"), "--var",
             f"SCENE='{SCENE.get(kind, 'ep0_19981')}'", "--var", f"AFTER='{OPEN[kind]}'",
             "--var", "NODES=1", "--var",f"STEPS='{(out / 'steps.txt').as_posix()}'", "--debugger", "--frames", "60000",
             "--timeout", "1500"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        good, bad = [], []
        if kind == "article":
            shots = {}
            for n, (number, _, _, _) in enumerate(steps):
                if number:
                    shots.setdefault(number, []).append(out / f"s{n:04d}.png")
            for number, taken in shots.items():
                if not all(shot.exists() for shot in taken):
                    ident, why = None, f"not shown (exit {done.returncode})"
                else:
                    ident = opened(taken[0], articles)
                    why = article(taken, articles[ident]) if ident else "opens no article the script has"
                (bad if why else good).append((ident or number, why, taken[0]))
                for shot in taken[1:] if not why else ():
                    shot.unlink()
            steps = []
        for n, (ident, text, _, _) in enumerate(steps):
            shot = out / f"s{n:04d}.png"
            if not shot.exists():
                bad.append((ident, f"not shown (exit {done.returncode})", shot))
                continue
            if kind == "keyword":
                # the list stands at the right edge, 6 px wide per letter of its longest word (rounded up to an odd count)
                left = 249 - 6 * max(len(word) | 1 for word in text)
                why = [found(shot, [word], left, (36, 110), slack=3) for word in text]
                for one, reason in zip(ident.split(" "), why):
                    (bad if reason else good).append((one, reason, shot))
                why = "".join(why)
            elif kind == "sound":  # centred on the monitor, top screen
                why = found(shot, [text], 126 - latin.text_width(text) // 2, (56, 76), 6, top=0)
                (bad if why else good).append((ident, why, shot))
            else:
                box = "logic_" + kind
                why = found(shot, lines_of(box, text), 7, (150, 178) if kind == "topic" else (96, 178))
                (bad if why else good).append((ident, why, shot))
            if not why and n % 25:
                shot.unlink()
        print(f"{kind} {part}: {len(good)} match, {len(bad)} to look at, {time.time() - start:.0f} s", flush=True)
        return good, bad

    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        results = list(pool.map(go, jobs))
    bad = [b for _, more in results for b in more]
    met = {i for found_, more in results for i, _, _ in found_ + more}
    bad += [(i, "no file number opened it", OUT) for i in articles if i not in met and not a.limit]
    for kind in kinds:
        seen = [i for (k, _, _), (good, _) in zip(jobs, results) if k == kind for i, _, _ in good]
        (OUT / f"shown_{kind}.txt").write_text("".join(f"{i}\t{english[i][1]}\n" for i in seen),
                                   encoding="utf-8")
    OUT.joinpath("bad.tsv").write_text("".join(f"{i}\t{why}\t{shot.relative_to(OUT).as_posix()}\n" for i, why, shot in bad),
                                 encoding="utf-8")
    print(f"{sum(len(g) for g, _ in results)} strings match, {len(bad)} to look at: {OUT / 'bad.tsv'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
