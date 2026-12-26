#!/usr/bin/env python3
"""Text coverage: which strings the game has drawn in some run of this build, for the skill's textcover.py.

    python -X utf8 tools/textcov.py          writes work/qa/cover/ and checks it against docs/text_unshown.tsv

Every English string of script/*.tsv gets a number (build/strings.tsv). Shown are: messages whose every page matched its
picture (tools/debug/textqa.py); topics, notes, keywords, track titles and database articles that did (menuqa.py); and
strings the menu drawing routine was given in a tour (tools/debug/tour.py --log). A string counts only as it reads now:
after an edit its page, its box or its menu has to be shown again."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import extract  # noqa: E402
import insert  # noqa: E402
import textfmt  # noqa: E402
from skill import SKILL  # noqa: E402

QA = ROOT / "work" / "qa"
COVER, STRINGS, WAIVED = QA / "cover", ROOT / "build" / "strings.tsv", ROOT / "docs" / "text_unshown.tsv"


def rows():
    return [r for path in sorted(extract.SCRIPT.glob("*.tsv")) for r in extract.read(path.stem) if r["en"]]


def messages():
    """Ids whose pages all matched on this build."""
    import build
    import textqa
    import view
    data, places = view.scripts(textqa.ROM), view.moved(textqa.ROM)
    passed = set((QA / "text" / "passed.tsv").read_text(encoding="utf-8").splitlines())
    drawn_with, out = textqa.common(textqa.ROM, None), []
    assert build.OUT == textqa.ROM
    for key in view.FILES:
        for at in view.messages(key)[0]:
            if str(at) in places[key]:
                pages = view.pages(key, [at], data[key], places)
                if all(textqa.cache_line(p, data[key], drawn_with) in passed for p in pages):
                    out.append(f"{key}:{at:x}")
    return out


def menus():
    """Ids and texts menuqa.py saw, if the text is still the same."""
    now = {r["id"]: r["en"] for r in rows()}
    seen = [line.split("\t", 1) for path in (QA / "menus").glob("shown_*.txt")
            for line in path.read_text(encoding="utf-8").splitlines()]
    return [i for i, text in seen if now.get(i) == text]


def drawn():
    """Ids of the strings the menu drawing routine got: whole, or line by line."""
    texts = set()
    for log in (QA / "drawn").rglob("log.txt"):
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("DRAW "):
                texts.add(bytes.fromhex(line[5:]).decode("cp932", "replace").strip(" \u3000"))
    out = []
    for r in rows():
        if r["box"] in ("msg", "occult_body", "logic_profile"):
            continue
        lines = [part.strip(" \u3000") for part in re.split(r"\[n\]", insert.fit(r["box"], r["en"], r["jp"]))]
        if all(any(re.fullmatch(re.escape(part).replace("%s", ".*"), t) for t in texts) if "%s" in part
               else not part or part in texts for part in lines):
            out.append(r["id"])
    return out


def main():
    number = {r["id"]: 0x1000 + i for i, r in enumerate(rows())}
    STRINGS.write_text("".join(f"{i}\t{n:x}\n" for i, n in number.items()), encoding="utf-8")
    for name, ids in (("messages", messages()), ("menus", menus()), ("drawn", drawn())):
        folder = COVER / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "log.txt").write_text("".join(f"TEXT {number[i]:x}\n" for i in ids if i in number), encoding="utf-8")
        print(f"{name}: {len(ids)}")
    return subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/textcover.py", str(COVER), str(STRINGS),
                           *(["--waive", str(WAIVED)] if WAIVED.exists() else [])], stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    assert textfmt
    sys.exit(main())
