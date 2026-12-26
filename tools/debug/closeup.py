#!/usr/bin/env python3
"""Visual review of sheets the reviewer calls unreadable at sheet scale: each is cut in an upper and a lower half, twice
the size, and passes only when both halves do.

    python -X utf8 tools/debug/closeup.py AGENT ID .. [--jobs 3]      e.g. closeup.py codex db_001_04 modes_kogure_01

Writes the halves and their verdicts to work/qa/halves/ and one verdict file for the whole sheets to work/qa/verdicts/.
Exit 1 when a half got no verdict; an issue is for `qa_gate.py check` to report."""
import argparse
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

TOUR, HALVES, VERDICTS = (ROOT / "work" / "qa" / n for n in ("tour", "halves", "verdicts"))


def cut(name):
    """The two halves of a sheet, split between two rows of tiles."""
    sheet = Image.open(TOUR / f"{name}.png").convert("RGB")
    middle = sheet.height // 2
    out = []
    for half, top, bottom in (("a", 0, middle), ("b", middle, sheet.height)):
        part = sheet.crop((0, top, sheet.width, bottom))
        path = HALVES / f"{name}__{half}.png"
        part.resize((part.width * 2, part.height * 2), Image.NEAREST).save(path)
        out.append((path.stem, path))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agent")
    ap.add_argument("names", nargs="+")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    HALVES.mkdir(parents=True, exist_ok=True)
    stem = f"closeup_{time.strftime('%m%d%H%M%S')}"
    chunk, answers = HALVES / f"{stem}.txt", HALVES / "verdicts"
    chunk.write_text("".join(f"{i}\t{p}\n" for n in a.names for i, p in cut(n)), encoding="utf-8")
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/vqa.py", a.agent, str(chunk), "--verdicts",
                    str(answers), "--brief", "docs/visual-qa-brief.md", "--glossary", "glossary.md", "--batch", "4",
                    "--jobs", str(a.jobs)], cwd=ROOT, stdin=subprocess.DEVNULL)
    given = {}
    path = answers / f"{stem}.tsv"
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        name, verdict, note = (line.split("\t") + ["", ""])[:3]
        given[name] = (verdict, note)
    rows, missing = [], []
    for name in a.names:
        halves = [given.get(f"{name}__{half}") for half in "ab"]
        if None in halves:
            missing.append(name)
            continue
        notes = "; ".join(note for verdict, note in halves if verdict != "ok")
        rows.append(f"{name}\t{'issue' if notes or any(v != 'ok' for v, _ in halves) else 'ok'}\t"
                    f"{notes or 'read in halves, twice the size'}\n")
    (VERDICTS / f"{stem}.tsv").write_text("".join(rows), encoding="utf-8")
    print("".join(rows) + (f"no verdict: {' '.join(missing)}\n" if missing else ""), end="")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
