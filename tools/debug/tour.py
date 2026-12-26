#!/usr/bin/env python3
"""QA tour: every menu, board, database entry, redrawn picture and chapter opening, as sheets for the visual review.

    python -X utf8 tools/debug/tour.py [NAME ..] [--rom build/hayarigami2_en.nds] [--out work/qa/tour] [--jobs 5]
    python -X utf8 tools/debug/tour.py --jp           the same tour on the dump -> work/qa/tour_jp (once)
    python -X utf8 tools/debug/tour.py --log          the menu runs again with drawlog.lua -> work/qa/drawn (textcov.py)
    python -X utf8 tools/debug/tour.py --list

A run is one cold boot with its own shots (OUT/_run/<name>/); its sheets are OUT/<name>_N.png, laid out alike for both
ROMs. A run made with this ROM and this route is not made again. The text of messages is textqa.py's job, not a tour's."""
import argparse
import concurrent.futures
import hashlib
import json
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "debug"), str(ROOT / "tools")]
import gfx  # noqa: E402
import save  # noqa: E402
import scenes  # noqa: E402
import view  # noqa: E402
from scriptdat import walk  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(f"{SKILL}/scripts")
import pool  # noqa: E402

DUMP, BUILT = ROOT / "rom" / "hayarigami2.nds", ROOT / "build" / "hayarigami2_en.nds"
WARP = ROOT / "tools" / "debug" / "warp.lua"
SAVES = ROOT / "work" / "saves"
WIDE = "WWWWWWWW"  # the widest name the name entry allows
CRASH = 0xC0000005  # DeSmuME's JIT dies on some screens: those runs are made again with the interpreter
TOP, BOTTOM = (0, 0, 256, 192), (0, 192, 256, 192)
BOARDS = {"ep0": 2, "ep1": 3, "ep2": 4, "ep3": 5, "kagome": 6, "kogure": 7, "yuuka": 8}  # warp.lua's BOARD
BOARD_SCENE = "ep0_19981"  # opens a board after one message; the other files' board scenes open theirs only at times
OPEN_BOARD = "-:200;a:6;-:150;a:6;-:180;"  # past the message in front of a board
FILES = 200  # database entries
UNLOCKED = "-:200;a:6;-:300;a:6;-:160;"  # scenario select with everything open: its two notices first
LOAD = "-:600;"  # title_load is on the slot list then


def shot(name):
    return f"!{name}:0;"


def run(scene, after="", nodes=False, names=None, crop=None, cols=None, per=None, sav=None, pics=(), frames=0, pair=True,
        board=None, steps=()):
    """A sheet must be readable at the reviewer's size, DS pixels doubled and about 1540 px across: a run with a twin
    from the original (pair) gets one column, as vqa.py puts the two sheets side by side; one without gets three."""
    return dict(scene=scene, after=after, nodes=nodes, names=names, crop=crop, cols=cols or (1 if pair else 3),
                per=per or (2 if pair else 6), sav=sav, pics=list(pics), frames=frames, pair=pair, board=board,
                steps=list(steps))


LAYOUT = ("crop", "cols", "per", "pair")  # what only the sheets depend on
VIEW_AT = 0xF81B6  # in arm9 RAM: the board's scroll position, x and y (u16 each); the game keeps it within the board
WINDOW = (0, 205, 256, 163)  # the part of the bottom screen that shows the board
STEP_X, STEP_Y = 176, 144  # less than the window by a name plate: each one is whole in some shot
COLUMNS, ROWS = 7, 7  # past the right and bottom edge of the largest board, 1280 x 960


def board(number):
    """The whole board, screen by screen: its position is set, as holding a key moves it at a speed that varies."""
    steps = []
    for row in range(ROWS):
        for column in range(COLUMNS):
            at = struct.pack("<HH", column * STEP_X, row * STEP_Y).hex()
            steps.append(f"A{VIEW_AT:x}={at}|-:30|r{row}c{column}")
    return run(BOARD_SCENE, OPEN_BOARD, nodes=True, board=number, steps=steps, crop=WINDOW, per=12, pair=False)


def modes(number):
    """A board's keyword slots, its notes and the zoom."""
    out = OPEN_BOARD + "l:6;-:90;" + shot("s1_out") + "r:6;-:90;" + shot("s2_in") + "y:6;-:90;" + shot("s3_slot")
    out += "a:6;-:90;" + shot("s4_list") + "b:6;-:60;y:6;-:90;" + shot("s5_notes")
    return run(BOARD_SCENE, out, nodes=True, board=number, pair=False)


def goto_file(n):
    """From file 0 of the database to the first file of n's shelf: Down is 40 files on, R is 10 (four shelves a row)."""
    return "down:6;-:60;" * (n // 40) + "r:6;-:60;" * (n % 40 // 10)


def next_file(n):
    """From file n to the next one; Right goes round within a shelf of 10. Stops at the end of a row of 40."""
    return "right:6;-:26;" + ("r:6;-:60;" if n % 10 == 9 else "")


def database(first, count):
    """The entries first .. first+count-1 (from 0): the list row, the top of the article and its end."""
    out = "-:60;" + goto_file(first)
    for n in range(first, first + count):
        out += shot(f"f{n + 1:03d}a") + "a:6;-:150;" + shot(f"f{n + 1:03d}b") + "down:900;-:12;" + shot(f"f{n + 1:03d}c")
        out += "b:6;-:130;" + next_file(n)
    return run("menu_db", out, nodes=True, crop=BOTTOM, per=12, pair=False)


def typed(word):
    """Keys that clear the name and type this one on the Latin page: rows of ten letters, the case changes the row."""
    out, row, column = "b:5;-:12;" * 8, 0, 0
    for letter in word:
        n = ord(letter.lower()) - ord("a")
        to_row, to_column = n // 10 + 3 * letter.islower(), n % 10
        out += "left:4;-:10;" * column + ("down:4;-:10;" * (to_row - row) or "up:4;-:10;" * (row - to_row))
        out += "right:4;-:10;" * to_column + "a:5;-:14;"
        row, column = to_row, to_column
    return out


def pictures():
    """Every redrawn picture a script shows (warp.lua's PICS), at the place its first use puts it."""
    art = [n for n in gfx.art() if re.fullmatch(r"(ci|bg)\d{4}", n) and n not in MENU_ART]
    where = {}
    for data in view.scripts(DUMP).values():
        events = [e for e in walk(data) if e[0] == "cmd"]
        for at, e in enumerate(events):
            if e[2] == 0x0899:
                put = next((x for x in events[at:at + 5] if x[2] == 0x089B), None)
                if put:
                    x, y = (int.from_bytes(put[3][i:i + 2], "little", signed=True) for i in (0, 2))
                    where.setdefault(int.from_bytes(e[3][:2], "little"), (x, y))
    specs = []
    for name in sorted(art, key=lambda n: (n[:2] == "bg", n)):
        x, y = where.get(int(name[2:]), (128, 96)) if name[:2] == "ci" else (0, 0)
        specs.append(f"{name}@{x}@{y}")
    return specs


MENU_ART = {"bg5557", "bg5560"}  # the two config screens: toured as menus


def runs():
    out = {}
    for key, number in BOARDS.items():
        out[f"board_{key}"], out[f"modes_{key}"] = board(number), modes(number)
    for first in range(0, FILES, 20):
        out[f"db_{first + 1:03d}"] = database(first, 20)
    pics = pictures()
    for i in range(0, len(pics), 27):
        out[f"pics_{i // 27 + 1}"] = run("ep0_10001", pics=pics[i:i + 27], crop=TOP, per=4)
    menu = {n: "" for n in scenes.menu_names()}
    for name in menu:
        nodes = name in ("menu_select", "title_sound")
        if name not in ("menu_select", "title_sound"):
            out[name] = run(name, "-:30;" + shot("a"), nodes=nodes)
    # the sound room with every track: five pages, a track that plays, the pages' last rows
    out["sound_all"] = run("title_sound", "-:60;" + shot("p1") + "".join(
        "right:6;-:60;" + shot(f"p{n}") for n in range(2, 6)) + "down:6;-:30;" + "a:6;-:200;" + shot("play") +
        "x:6;-:60;" + shot("x") + "start:6;-:60;" + shot("start"), nodes=True)
    out["sound_locked"] = run("title_sound", "-:60;" + shot("p1") + "".join(
        "right:6;-:60;" + shot(f"p{n}") for n in range(2, 6)))
    # the side stories, all sixteen
    out["sukima_all"] = run("menu_select", "-:200;" + shot("a_notice") + "a:6;-:300;" + shot("b_notice") + "a:6;-:160;" +
                            shot("c_select") + "left:6;-:120;" + shot("d_side") + "a:6;-:260;" + "".join(
                                shot(f"e{n:02d}") + "down:6;-:40;" for n in range(1, 17)), nodes=True, pair=False)
    # the scenario select, every chapter
    out["select_all"] = run("menu_select", UNLOCKED + "".join(
        shot(f"s{n:02d}") + "right:6;-:120;" for n in range(1, 11)) + "a:6;-:200;" + shot("t_in") + "down:6;-:60;" +
        shot("u_in") + "down:6;-:60;" + shot("v_in"), nodes=True, pair=False)
    out["option_all"] = run("menu_option", "".join(shot(f"o{n:02d}") + "down:6;-:30;" for n in range(1, 9)) + "a:6;-:120;" +
                            shot("p") + "b:6;-:120;" + shot("q"))
    out["title_option_all"] = run("title_option", "".join(shot(f"o{n:02d}") + "down:6;-:30;" for n in range(1, 9)) +
                                  "a:6;-:120;" + shot("p") + "b:6;-:120;" + shot("q"))
    # what the script itself asks: a board's answer with its verdicts, saving after a chapter, the names in the prologue
    out["ask_answer"] = run(BOARD_SCENE, OPEN_BOARD + "x:6;-:200;" + shot("wait") + "-:150;" + shot("ask") + "left:6;-:30;" +
                            shot("yes") + "a:6;-:200;" + "".join(shot(f"v{n:02d}") + "-:60;" for n in range(1, 6)) + "".join(
        shot(f"v{n:02d}") + "a:6;-:75;" for n in range(6, 30)), nodes=True, board=2, pair=False)
    out["ask_save"] = run("ep3_47099", "-:200;" + shot("q"))
    out["ask_name"] = run("op_2", "a:5;-:75;" * 50 + "-:300;" + shot("surname") + "start:6;-:90;" + shot("sure") +
                          "left:6;-:30;a:6;-:300;" + shot("given") + "start:6;-:90;" + shot("sure2"))
    # the secret: this name in the prologue opens the Domyoji story (arm9 0x020112F0 compares it with two strings)
    out["ask_secret"] = run("op_2", "a:5;-:75;" * 50 + "-:300;" + typed("Domyoji") + shot("surname") +
                            "start:6;-:90;left:6;-:30;a:6;-:300;" + typed("Akihiko") + shot("given") +
                            "start:6;-:90;left:6;-:30;a:6;-:300;" + "".join(
        shot(f"x{n:02d}") + "a:5;-:75;a:5;-:75;" for n in range(1, 15)), pair=False)
    out["menu_walk"] = run("menu", "".join(shot(f"w{n:02d}") + "down:6;-:30;" for n in range(1, 6)) + "right:6;-:30;" +
                           "".join(shot(f"w{n:02d}") + "down:6;-:30;" for n in range(6, 11)), pair=False)
    out["menu_stop_name"] = run("menu_name", "select:6;-:120;" + shot("a"))
    opened = "a:6;-:200;b:6;-:200;x:6;-:90;t48,47:10;-:60;a:12;-:300;"  # from a game just saved to the delete screen
    out["delete_data"] = run("menu_saved", opened + shot("a") + "a:6;-:150;" + shot("b") + "left:6;-:20;a:6;-:300;" +
                             shot("c") + "a:6;-:200;" + shot("d"))
    out["delete_system"] = run("menu_saved", opened + "x:6;-:150;" + shot("a"))
    out["leave_sound"] = run("title_sound", "b:6;-:150;" + shot("a"), nodes=True)
    out["select_menu"] = run("menu_select", UNLOCKED + "x:6;-:150;" + shot("a") + "down:6;-:30;" + shot("b") + "down:6;-:30;" +
                             shot("c") + "down:6;-:30;" + shot("d") + "down:6;-:30;" + shot("e") + "a:6;-:300;" + shot("f"),
                             nodes=True)
    # with a save in the slot the same keys end on the save screen of the scenario select, whose slot reads differently
    out["select_save"] = run("menu_delete", "-:30;" + shot("a") + "a:6;-:150;" + shot("b") + "left:6;-:20;a:6;-:300;" +
                             shot("c") + "a:6;-:200;" + shot("d"), sav="chapters_1")
    # the widest names: where the game puts them outside the messages
    out["names_menu"] = run("menu_name", "-:30;" + shot("a") + "start:6;-:80;" + shot("b") + "left:6;-:30;a:6;-:300;" +
                            shot("c") + "start:6;-:80;left:6;-:30;a:6;-:300;" + shot("d"), names=f"{WIDE},{WIDE}")
    out["names_save"] = run("menu_save", "-:60;" + shot("a") + "a:6;-:200;" + shot("b") + "left:6;-:20;a:6;-:400;" + shot("c"),
                            names=f"{WIDE},{WIDE}")
    for name in ("chapters_1", "chapters_2", "chapters_3", "chapters_4"):
        out[f"slots_{name}"] = run("title_load", "-:30;" + shot("a") + "down:6;-:40;" + shot("b") + "down:6;-:40;" + shot("c"),
                                   sav=name)
    # an animation with words in it: the video recorder's blue screen (anime0701)
    out["video"] = run("ep1_22501", "-:60;" + "a:5;-:75;" * 34 + "".join(
        "a:5;-:75;" + shot(f"v{n}") for n in range(1, 13)), pair=False)
    # the staff rolls run 18,000 frames
    rolls = "".join("-:260;" + shot(f"c{n:02d}") for n in range(1, 73))
    out["credits"], out["credits_new"] = run("ep3_6001", rolls, pair=False), run("new_7000", rolls, pair=False)
    # chapter openings, played by pressing A: no twin, the pages differ
    for scene in scenes.scenes():
        if scene not in (BOARD_SCENE, "ep3_6001", "new_7000"):
            out[f"flow_{scene}"] = run(scene, "-:60;" + "".join(
                shot(f"p{n}") + "a:5;-:75;a:5;-:75;a:5;-:75;" for n in range(1, 9)), cols=4, per=8, pair=False)
    return out


def make_saves():
    """Saves whose three slots stand in three chapters, with the widest names in the English copy."""
    base = ROOT / "work" / "states" / "_run" / "menu_saved" / "hayarigami2.dsv"
    chapters = ["op_1", "ep0_10001", "ep1_20001", "ep2_30001", "ep3_40001", "kagome_60001", "kogure_50001", "yuuka_70001",
                "domyouji_80001", "new_90001", "ep3_49001", "kagome_69001"]
    SAVES.mkdir(parents=True, exist_ok=True)
    for i in range(0, 12, 3):
        for jp in (False, True):
            data = bytearray(base.read_bytes())
            one = data[save.slot_at(1):save.slot_at(1) + save.SLOT_LEN]
            for slot, scene in enumerate(chapters[i:i + 3], 1):
                at = save.slot_at(slot)
                data[at:at + save.SLOT_LEN] = one
                if not jp:
                    for off in (0x204, 0x224):
                        data[at + off:at + off + 9] = WIDE.encode() + b"\0"
                save.set_scene(data, slot, scene)
            save.fix(data)
            (SAVES / f"stress_chapters_{i // 3 + 1}{'_jp' if jp else ''}.dsv").write_bytes(data)


def frames_of(after):
    """Frames an AFTER route lasts."""
    return sum(int(n) for _, n in re.findall(r"([^:;]+):(\d+)", after))


def command(rom, r, out, debugger, log=False):
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out), "--script", str(WARP),
           *(["--script", str(WARP.with_name("drawlog.lua"))] if log else []),
           "--var", f"SCENE='{r['scene']}'", "--frames",
           str(5000 + frames_of(r["after"] + ";".join(r["steps"])) + 160 * len(r["pics"])),
           "--timeout", "1200"]
    for key, value in (("AFTER", r["after"]), ("PICS", ",".join(r["pics"])), ("NAMES", r["names"])):
        if value:
            cmd += ["--var", f"{key}='{value}'"]
    if r["nodes"]:
        cmd += ["--var", "NODES=1"]
    if r["board"]:
        cmd += ["--var", f"BOARD={r['board']}"]
    if r["steps"]:
        (out / "steps.txt").write_text("\n".join(r["steps"]) + "\n", encoding="ascii")
        cmd += ["--var", f"STEPS='{(out / 'steps.txt').as_posix()}'"]
    if r["sav"]:
        cmd += ["--sav", str(SAVES / f"stress_{r['sav']}{'_jp' if rom == DUMP else ''}.dsv")]
    return cmd + (["--debugger"] if debugger else [])


def shots_wanted(r):
    return ([s.split("@")[0] for s in r["pics"]] or [s.split("|")[2] for s in r["steps"]]
            or re.findall(r"!(\w+):", r["after"]))


def sheets(name, r, folder, out):
    """The run's shots, in order, on sheets of r['per']."""
    done, layout = folder / "layout", json.dumps([r[k] for k in LAYOUT])
    if done.exists() and done.read_text() == layout and done.stat().st_mtime > (folder / "done").stat().st_mtime:
        return
    for old in out.glob(f"{name}_[0-9][0-9].png"):
        old.unlink()
    wanted = shots_wanted(r)
    for i in range(0, len(wanted), r["per"]):
        cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/sheet.py",
               *(str(folder / f"{n}.png") for n in wanted[i:i + r["per"]]), "--cols", str(r["cols"]), "--div", "1",
               "--out", str(out / f"{name}_{i // r['per'] + 1:02d}.png")]
        if r["crop"]:
            cmd += ["--crop", ",".join(map(str, r["crop"]))]
        if r["pair"]:  # three columns are doubled by vqa.py
            cmd += ["--zoom", "2"]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    done.write_text(layout)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="runs, or the start of their names")
    ap.add_argument("--rom", type=Path, default=BUILT)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args()
    rom = DUMP if a.jp else a.rom.resolve()
    out = (a.out or ROOT / "work" / "qa" / ("tour_jp" if a.jp else "drawn" if a.log else "tour")).resolve()
    todo = {n: r for n, r in runs().items() if (not a.names or any(n.startswith(p) for p in a.names))
            and (r["pair"] or not a.jp) and not (a.log and n.startswith(("flow_", "pics_", "credits", "board_")))}
    if a.list:
        print("\n".join(f"{n}\t{len(shots_wanted(r))} shots" for n, r in todo.items()))
        return 0
    if not todo:
        sys.exit("no such run")
    out.mkdir(parents=True, exist_ok=True)
    make_saves()
    sha1 = hashlib.sha1(rom.read_bytes()).hexdigest()
    print(f"{len(todo)} runs on {rom.name} ({sha1[:8]}) -> {out}", flush=True)
    start = time.time()

    def key(name):
        route = {k: v for k, v in todo[name].items() if k not in LAYOUT}
        return hashlib.sha1((sha1 + json.dumps(route, sort_keys=True)).encode()).hexdigest()

    def one(name):
        r, folder = todo[name], out / "_run" / name
        for old in folder.glob("*.png"):
            old.unlink()
        folder.mkdir(parents=True, exist_ok=True)
        for debugger in ([True] if r["nodes"] or a.log else [False, True]):
            rc = pool.run_cmd(command(rom, r, folder, debugger, a.log), folder / "emu.log", 1500)
            if rc != CRASH:
                break
        missing = [n for n in shots_wanted(r) if not (folder / f"{n}.png").exists()]
        if rc or missing:
            print(f"{name}: exit {rc}, no {' '.join(missing[:5])}", flush=True)
            return rc or 1
        print(f"{name}: {len(shots_wanted(r))} shots, {time.time() - start:.0f} s", flush=True)
        return 0

    done = pool.run_pool(list(todo), one, workers=a.jobs, key=key, marker=lambda n: out / "_run" / n / "done",
                         cost=lambda n: frames_of(todo[n]["after"]) * (3 if todo[n]["nodes"] else 1))
    bad = {n: r for n, r in done.items() if r not in ("ok", "skipped")}
    if not a.log:
        with concurrent.futures.ThreadPoolExecutor(6) as laying:
            list(laying.map(lambda n: sheets(n, todo[n], out / "_run" / n, out), [n for n in done if n not in bad]))
    if a.jp and not a.names:  # a twin nobody asks for any more would still be put beside the English
        for old in out.glob("*_[0-9][0-9].png"):
            if old.stem[:-3] not in todo:
                old.unlink()
    print(f"{len(done) - len(bad)} of {len(done)} runs ok, {time.time() - start:.0f} s" + "".join(
        f"\n{n}: {r}" for n, r in bad.items()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
