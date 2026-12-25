"""The translator's form (tools/tlform.py) and the batch checks. Needs script/*.tsv, not the ROM."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import batches
import extract
import insert
import textfmt
import tlform


def entry(stored, box="msg", limit=0):
    return {"id": "t:0", "box": box, "stored": stored, "jp": tlform.short(stored, box, lambda arg: "語"), "en": "",
            "max": limit}


def test_every_string_keeps_its_codes():
    """Short form and back: every code but ruby and wrapping [n] returns, in order."""
    wrap = re.compile(r"\[n\]|\[/?rb[^\]]*\]")
    for path in extract.SCRIPT.glob("*.tsv"):
        for row in extract.read(path.stem):
            back = tlform.expand(tlform.short(row["jp"], row["box"]), row["jp"])
            want = wrap.sub("", row["jp"])
            if "[kw:" in want:  # word[kw:N=word] becomes [kw:N]word[/kw]
                assert textfmt.encode_message(wrap.sub("", back)).replace(b"\0", b"") == \
                    textfmt.encode_message(want).replace(b"\0", b""), row["id"]
            else:
                assert re.sub(r"[ \[n\]]", "", wrap.sub("", back)) == re.sub(r"[ \[n\]]", "", want), row["id"]


def test_english_round_trip():
    stored = "「あ[wait:20][c:0193:00]い」[w][choice:b60a0000]う[/choice][choice:b70a0000]え[/choice][var:f811][e]"
    english = '"A[c1]b"[w][choice1]C[/choice][choice2]D[/choice][v1][e]'
    full = tlform.expand(english, stored)
    assert full == '"A[wait:20][c:0193:00]b"[w][choice:b60a0000]C[/choice][choice:b70a0000]D[/choice][var:f811][e]'
    assert tlform.short_en(full, stored) == english


def test_checks():
    terms = [(["小暮"], ["Kogure"], ["Kogura"])]
    e = entry("「小暮さん」[wait:20][w]行くぞ[p]")
    assert batches.problems(e, '"Kogure-san."[c1][w]Off we go.[p]', terms) == []
    assert batches.problems(e, '"Kogure."[c1][w]Off we go.[p]', terms) == ["honorific さん needs -san"]
    assert any("out of order" in p for p in batches.problems(e, '"Kogure-san."[w][c1]Off we go.[p]', terms))
    assert any("control codes" in p for p in batches.problems(e, '"Kogure-san."[w]Off we go.[p]', terms))
    assert any("name order" in p for p in batches.problems(entry("[name:0][name:1]だ[p]"), "[name:0] [name:1].[p]", []))
    topic = entry("短い", "logic_topic", 45)
    assert batches.problems(topic, "x" * 46, []) and not batches.problems(topic, "Short", [])


def pages(text):
    return [page.replace("[n]", " ") for page in insert.wrap_message(text).split("[np]")]


def test_pages_turn_at_a_sentence():
    first = "This is the first sentence of a message that is rather long, and it goes on for some lines yet."
    second = "Then a second sentence follows, long enough that both of them together cannot fit on four lines."
    assert pages(f"{first} {second}[p]") == [first, f"{second}[p]"]


def test_no_lone_word_on_a_page():
    text = "word " * 36 + "and the tail[p]"
    assert len(insert.wrap_message(text).split("[np]")[1]) > 40
    assert "".join(pages(text)).replace(" ", "") == text.replace(" ", "")


def test_marked_words_stay_on_one_line():
    text = "Lately they have used satellites in [kw:4]a system that monitors[/kw] people with criminal records.[p]"
    assert "[kw:4]a system that monitors[/kw]" in insert.wrap_message(text)


def test_width_is_the_builds():
    e = entry("え[p]", "keyword")
    assert batches.width_problems(e, "W" * 40) and insert.BOX["keyword"][0] == 144
