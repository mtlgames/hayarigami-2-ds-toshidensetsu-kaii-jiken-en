"""Font files, English glyphs, the hook block and the message wrapping. ROM parts skip when rom/ is absent."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import hooks
import insert
import latin
import nftr
import textfmt

needs_rom = pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def image():
    return build.Image(build.ROM.read_bytes())


@needs_rom
@pytest.mark.parametrize("path", ["g2d/font_00.NFTR", "g2d/font_01.NFTR", "g2d/font_ruby.NFTR"])
def test_font_roundtrip(image, path):
    font = nftr.Font.parse(image.files[path])
    again = nftr.Font.parse(font.build())
    assert again.glyphs == font.glyphs and again.cmap == font.cmap


@needs_rom
@pytest.mark.parametrize("path,ink", latin.FONTS.items())
def test_english_glyphs_reach_the_font(image, path, ink):
    old = nftr.Font.parse(image.files[path])
    font = nftr.Font.parse(latin.patch_font(nftr.Font.parse(image.files[path]), ink).build())
    for char in [chr(c) for c in range(0x20, 0x7F)] + list(latin.CODES):
        raw = latin.to_sjis(char).encode("cp932")
        assert font.width(int.from_bytes(raw, "big")) == latin.width(char), char
    kanji = int.from_bytes("風".encode("cp932"), "big")
    assert font.glyphs[font.cmap[kanji]] == old.glyphs[old.cmap[kanji]]


@needs_rom
def test_hook_block_is_the_third_autoload(image):
    code = hooks.Arm9(image.arm9)
    where = code.string(hooks.RAM + 0x6E508, b"No data")
    out = code.finish()
    start, end = struct.unpack_from("<II", out, hooks.PARAMS)
    assert end - start == 36 and end == hooks.RAM + len(out)
    base, size, bss = struct.unpack_from("<3I", out, end - 12 - hooks.RAM)
    assert (base, bss) == (hooks.BASE, 0)
    block = out[start - hooks.RAM - size:start - hooks.RAM]
    assert block[where - base:].startswith(b"No data\0")
    assert struct.unpack_from("<I", out, hooks.ARENA_LO)[0] == base + size


def lines_of(text):
    return [latin.text_width(insert.CODE.sub("", part)) for part in insert.re.split(r"\[(?:n|w|np|p|e)\]", text)]


def test_wrap_keeps_every_word_and_the_box():
    text = " ".join(["Kazami-san reads every file in the basement archive."] * 12) + "[p]"
    out = insert.wrap_message(text)
    assert max(lines_of(out)) <= insert.LINE
    assert out.replace("[np]", " ").replace("[n]", " ") == text
    assert all(page.count("[n]") < insert.LINES for page in out.split("[np]"))


def test_choices_have_their_own_box():
    choice = "[choice:01000000]Ask her about the painting in the gallery and wait[/choice]"
    out = insert.wrap_message("One.[n]Two.[n]Three.[n]I wonder.[n]" + choice * 3 + "[e]")
    assert "[np]" not in out and out.count("[n]") == 4 + 3
    with pytest.raises(insert.Fit):
        insert.wrap_message("Hm.[n]" + choice * 4 + "[e]")


def test_first_choice_opens_a_line():
    choice = "[choice:01000000]The first one[/choice][choice:02000000]The second[/choice][e]"
    assert insert.wrap_message("Which?[c:0193:80]" + choice) == "Which?[c:0193:80][n]" + choice
    assert insert.wrap_message("Which?[n][c:0193:80]" + choice) == "Which?[n][c:0193:80]" + choice


def test_crowded_choices_leave_fewer_lines_above():
    line = "abcdefghijklmnopqrstuvwxyzabcdefghijklm"
    choice = "[choice:01000000]" + "abcdefghijklmnopqrstuvwxyzabcde" + "[/choice]"
    out = insert.wrap_message("[n]".join([line] * 4) + "[n]" + choice * 3 + "[e]")
    assert "[np]" in out and not any(insert.crowded(page) for page in out.split("[np]"))


def test_closing_codes_stay_on_the_last_page():
    full = "one[n]two[n]three[n]four"
    assert insert.wrap_message(full + "[n][p]") == full + "[p]"
    assert insert.wrap_message(full + "[w][c:00cb][e]") == full + "[w][c:00cb][e]"
    assert insert.wrap_message(full + "[w]five[p]") == full + "[np]five[p]"


def test_no_word_alone_on_the_last_line():
    text = "I looked at the number on the screen and hesitated a little, but in the end I decided to answer."
    assert insert.wrap_message(text + "[p]").endswith("I decided[n]to answer.[p]")
    assert insert.wrap_message("Too few.[n]words[p]") == "Too few.[n]words[p]"  # the translator's own break stays


def test_a_page_turns_at_the_end_of_a_sentence():
    text = ("Everyone must have experienced it at least once.[w]A dream come true, deja vu, a sudden sense of foreboding: "
            "something in the family of the 'precognitive dream', as they call it.[p]")
    assert "at[n]least once.[np]A dream" in insert.wrap_message(text)  # at the press of a button, not inside the next one


def test_no_page_of_effects_alone():
    text = "[n]".join(["a" * 30] * 8) + "[n][wait:60][c:00d8:80808000b4000000][wait:30][e]"  # too much for one page
    pages = insert.wrap_message(text, lines=8).split("[np]")
    assert len(pages) == 2 and all("a" in page for page in pages)


def test_keyword_brackets_bring_their_own_space():
    words = {1: "almost lovers"}
    out = insert.wrap_message("You could call them [var:0100] if you like.[p]", words)
    assert out == "You could call them[var:0100]if you like.[p]"


def test_leading_spaces_stay():
    assert insert.wrap_message("   A friend of a friend[n]  told me[p]") == "   A friend of a friend[n]  told me[p]"


@needs_rom
def test_page_height_comes_from_the_message(image):
    script = textfmt.Script(image.files["dat/episode1.dat"], "ep1")
    entries = {e.id: e for e in script.entries}
    assert insert.page_lines(script.head(entries["ep1:b3ec"])) == 8
    assert insert.page_lines(script.head(entries["ep1:bbd80"])) == insert.LINES


@needs_rom
def test_one_line_boxes_refuse_what_does_not_fit():
    assert insert.fit("button", "Yes", "はい", 0, 0) == "Yes"
    with pytest.raises(insert.Fit):
        insert.fit("button", "Affirmative", "はい", 0, 0)
    with pytest.raises(insert.Fit):  # the player's names go in front
        insert.fit("prompt", "Is this name correct?", "[n]でよろしいですか？", 0, 0)


def test_profile_has_no_lone_last_word():
    out = insert.profile("Rank: Senior Superintendent. He is scary, sir.", "あ[n]い[n]")
    assert out == "Rank: Senior Superintendent. He is[n]scary, sir.[n]"


def test_name_entry_letters_page_keeps_its_size():
    page = hooks.letters()
    assert len(page) == 8 * 10 * 3
    keys = [page[i:i + 3].rstrip(b"\0").decode("cp932") for i in range(0, len(page), 3)]
    assert "".join(k for k in keys if k != "\u3326")[:52] == "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def test_copied_strings_are_written_in_place(image):
    limits = {e.id: e.max for e in textfmt.sources(image)["arm9"].entries}
    assert {f"arm9:{at:x}": size for at, size in textfmt.COPIED.items()}.items() <= limits.items()


def test_moved_messages_are_found(image):
    script = textfmt.Script(image.files["dat/opening.dat"], "op")
    entry = next(e for e in script.entries if e.jp.endswith("[p]"))
    offset = int(entry.id.split(":")[1], 16)
    new = script.build({entry.id: "One[np]Two[np]Three[p]"})
    pages = script.moved[offset]
    assert len(pages) == 3
    assert all(new[p:p + 12] == script.head(entry) for p in pages)
