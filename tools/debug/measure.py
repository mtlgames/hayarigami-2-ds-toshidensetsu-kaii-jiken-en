#!/usr/bin/env python3
"""Box measuring: every string filled to its box's exact pixel budget (insert.BOX, BODY, PROFILE) and ending in |,
then a shot of each box. A | that is cut or past the frame means the budget is too wide.

    python -X utf8 tools/debug/measure.py [--only save_slots,notice] [--jobs 6] [--no-build]

Writes build/measure.nds and work/qa/measure/<shot>.png."""
import argparse
import concurrent.futures
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import ndspy.lz10  # noqa: E402
import ndspy.rom  # noqa: E402

import build  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import textfmt  # noqa: E402
from scriptdat import walk  # noqa: E402
from skill import SKILL  # noqa: E402
from torture import exact, lines  # noqa: E402
from view import moved  # noqa: E402

ROM = ROOT / "build" / "measure.nds"
OUT = ROOT / "work" / "qa" / "measure"
SAVE = ROOT / "work" / "qa" / "measure" / "_save" / "hayarigami2.dsv"  # written by the dump, so its names are Japanese
# scenario select with everything open: close its two notices (each ignores A for its first 120 frames)
UNLOCKED = "-:200;a:6;-:300;a:6;-:160;"
MESSAGES = {"ep0:34a0": 0, "ep0:b46c": 0}  # torture lines to shoot: message id -> page
BOARD ="-:200;a:6;-:150;a:6;-:150;"  # logic diagram: past its message, cursor free
# shot: (scene, input after it, every story flag set, frames[, message or command to view])
SHOTS = {
    "save_slots": ("title_load", "", False, 2400),
    "save_ask": ("menu_save_ask", "", False, 3000),
    "saved": ("menu_saved", "", False, 3200),
    "title_ask": ("menu_title_ask", "", False, 3000),
    "menu_help": ("menu", "", False, 2700),
    "menu_name": ("menu_name", "", False, 3000),
    "name_ask": ("menu_name", "-:60;start:6;-:80;left:6;-:30;a:6;-:300;start:6;-:80;left:6;-:30;a:6;-:300", False, 3950),
    "db": ("menu_db", "", False, 3000),
    "db_chapter": ("menu_db", "", True, 3000),
    "db_entry": ("menu_db_entry", "", False, 3500),
    "sound": ("title_sound", "", True, 2500),
    "sound_late": ("title_sound", "right:6;-:60;right:6;-:60;right:6;-:60;down:6;-:20;down:6;-:60", True, 2800),
    "notice": ("menu_select", "-:200;", True, 3260),
    "notice2": ("menu_select", "-:200;a:6;-:140", True, 3400),
    "sukima": ("menu_select", UNLOCKED + "left:6;-:120;a:6;-:260", True, 4150),
    "slot": ("ep0_17811", "-:10", False, 2420),
    "topic": ("ep0_19981", BOARD + "-:30;y:6;-:150;a:6;-:200", True, 3200),
    "profile": ("ep0_19981", BOARD + "-:30;y:6;-:150;y:6;-:150;a:6;-:150", True, 3340),
    "question": ("ep3_41001", "", False, 2890, "ep3", "question"),
    "name_prompt": ("op_4", "", False, 2890, "op", "name_prompt"),
    "message": ("ep0_10001", "", False, 2890, "ep0", "ep0:34a0"),
    "choice": ("ep0_10001", "", False, 2890, "ep0", "ep0:b46c"),
    "occult_popup": ("ep0_10001", "-:100;a:6;-:120;a:6;-:120", False, 2720),
}


def full(entry):
    """The entry's text at its box's budget, within its byte field."""
    if entry.box == "msg":
        return ""
    if "%s" in entry.jp:
        return entry.jp.replace("\u3000", " ")
    if entry.box in ("occult_body", "logic_profile"):
        room = insert.BODY if entry.box == "occult_body" else insert.PROFILE
        return "[n]".join([exact(room)] * (entry.jp.count("[n]") + 1))
    text = exact(insert.BOX[entry.box][0])
    rows = entry.jp.count("[n]") + 1
    if entry.max and len(text) > entry.max:
        text = text[:entry.max - 1] + "|"
    return ("[n]" if entry.jp.startswith("[n]") else "") + "[n]".join([text] * (rows - entry.jp.startswith("[n]")))


def command_at(key, box):
    """The offset, in the built script, of the first command that draws a box's text (the string viewer's target)."""
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    data = rom.files[rom.filenames.idOf(f"dat/{textfmt.SCRIPTS[key]}.dat")]
    data = ndspy.lz10.decompress(data) if data[:1] == b"\x10" else data
    if box in MESSAGES:  # an id: its page in this build
        return moved(ROM)[key][str(int(box.split(":")[1], 16))][MESSAGES[box]]
    ops = [op for op, (name, _) in textfmt.ARG_TEXT.items() if name == box]
    return next(e[1] for e in walk(data) if e[0] == "cmd" and e[2] in ops)


def make_save():
    """A save with slot 1 in use, for the slot list."""
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(build.ROM), "--out",
                    str(SAVE.parent), "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
                    "--var", "SCENE='menu_saved'", "--frames", "3400"], check=True, stdout=subprocess.DEVNULL)


def shoot(name, scene, after, flags, frames, key=None, box=None):
    if name == "save_slots" and not SAVE.exists():
        make_save()
    out = OUT / "_run" / name
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(ROM), "--out", str(out),
           "--script", str(ROOT / "tools" / "debug" / "warp.lua"), "--var", f"SCENE='{scene}'",
           "--frames", str(frames)]
    if key:
        cmd += ["--var", f"VIEW='{key}:{command_at(key, box):x}'"]
    if after:
        cmd += ["--var", f"AFTER='{after}'"]
    if flags:
        cmd += ["--var", "NODES=1"]
    if flags or name == "slot":  # patched code and logic boards need the interpreter, three times slower than the JIT
        cmd += ["--debugger"]
    if name == "save_slots":
        cmd += ["--sav", str(SAVE)]
    done = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    if done.returncode == 0:
        shutil.copy(out / "final.png", OUT / f"{name}.png")
    return name, done.returncode, done.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()
    if not a.no_build:
        image = build.Image(build.ROM.read_bytes())
        texts = {name: {e.id: full(e) for e in source.entries if e.box != "msg"}
                 for name, source in textfmt.sources(image).items()}
        texts["episode0"].update({i: text for i, text in lines().items() if i in MESSAGES})
        where = insert.apply(image, texts)
        insert.write(ROM, image.pack(), where)
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = [n for n in SHOTS if not a.only or n in a.only.split(",")]
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for name, rc, text in pool.map(lambda n: shoot(n, *SHOTS[n]), wanted):
            print(f"{name}: exit {rc}" + (f"\n{text}" if rc else ""), flush=True)
            failed += rc != 0
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    assert latin.text_width(exact(100)) == 100
    main()
