"""A reviewer agent's report -> work/tl/fix_NAME.tsv for `batches.py fix`, without retyping its corrections.

    python -X utf8 tools/review_fixes.py REPORT NAME [--skip ID,ID]

REPORT is the agent's output file (JSON lines: its last message counts) or a text file. Issue lines are
`id<TAB>problem<TAB>full corrected English`; everything else in the report is left out. Prints the count and any
issue line that is not in that form, to be handled by hand.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r"^`?((?:ep\d|op|arm9|keyword|logic|occult|sukima|ex_\w+):[\w:]+)")


def last_message(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("{"):
        return text
    last = ""
    for line in text.splitlines():
        message = json.loads(line).get("message") or {}
        if message.get("role") != "assistant":
            continue
        content = message.get("content")
        parts = [content] if isinstance(content, str) else [c["text"] for c in content if c.get("type") == "text"]
        last = "\n".join(parts) if any(p.strip() for p in parts) else last
    return last


def fixes(report, skip=()):
    rows, odd = {}, []
    for line in report.splitlines():
        m = ID.match(line)
        if not m or m[1] in skip:
            continue
        cells = line.strip("`").split("\t")
        if len(cells) == 3 and cells[2].strip():
            rows[m[1]] = cells[2].rstrip()  # leading spaces are layout
        else:
            odd.append(line)
    return rows, odd


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("name")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    rows, odd = fixes(last_message(Path(a.report)), a.skip.split(","))
    out = ROOT / "work/tl" / f"fix_{a.name}.tsv"
    out.write_text("".join(f"{k}\t{v}\n" for k, v in rows.items()), encoding="utf-8", newline="\n")
    print(f"{len(rows)} corrections to {out.name}")
    print("\n".join(f"  by hand: {line[:200]}" for line in odd))
