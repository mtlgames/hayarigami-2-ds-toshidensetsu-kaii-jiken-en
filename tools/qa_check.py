#!/usr/bin/env python3
"""Phase 8's check: is the build in build/ the one that was shown, read and passed?

    python -X utf8 tools/qa_check.py

Runs at the same time: a smoke boot; the visual review's gate (every sheet has a verdict, no open issue, sheets made from
this build); text coverage (every string shown by textqa.py, menuqa.py or the tour's log, or waived with a reason in
docs/text_unshown.tsv); the redrawn graphics' check; the centring of the yes/no boxes in the tour's shots. The shots, the
verdicts and the text checks themselves are made by tools/debug/tour.py, textqa.py, menuqa.py and the skill's vqa.py."""
import concurrent.futures
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

BUILT, QA = "build/hayarigami2_en.nds", "work/qa"
BOX = ["--diff", "60", "--ink", "215,205,200", "--tol", "3"]
# shot of the tour -> the rows of its box, inside the frame
CENTRED = {
    "menu_save_ask/a": ["32,271,192,14"],
    "menu_saved/a": ["32,269,192,13", "32,281,192,13", "32,294,192,13"],
    "menu_title_ask/a": ["32,271,192,14"],
    "names_menu/b": ["32,272,192,14"],
    "names_menu/d": ["32,260,192,11", "32,272,192,14"],
}


def checks():
    out = {
        "smoke": [f"{SKILL}/scripts/emu.py", BUILT, "--out", f"{QA}/smoke", "--route", "tools/routes/boot.txt", "--smoke"],
        "visual review": [f"{SKILL}/scripts/qa_gate.py", "check", f"{QA}/manifest.tsv", f"{QA}/verdicts"],
        "text coverage": ["tools/textcov.py"],
        "graphics": ["tools/gfx.py", "check"],
        "database headers": ["tools/gfx_terms.py", "--check"],
    }
    for shot, rects in CENTRED.items():
        out[f"centred {shot}"] = [f"{SKILL}/scripts/inkbox.py", f"{QA}/tour/_run/{shot}.png", *rects, *BOX]
    return out


def main():
    def go(item):
        name, cmd = item
        done = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        return name, done.returncode, done.stdout.strip()

    bad = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for name, rc, text in pool.map(go, checks().items()):
            bad += rc != 0
            tail = "\n".join(text.splitlines()[-12:] if rc else text.splitlines()[-1:])
            print(f"{'ok  ' if rc == 0 else 'FAIL'} {name}: {tail}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
