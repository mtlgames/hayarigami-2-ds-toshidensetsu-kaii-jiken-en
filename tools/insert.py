#!/usr/bin/env python3
"""English text -> what each box stores: wrapping, paging, character codes. Used by build.py and marker.py.

A message is written as running text. The build breaks its lines at LINE pixels and starts a new page after LINES
lines ([np]: the engine's page break, then a new message). Codes stay where the translator put them; [n] forces a
line break. Notes: docs/re/text-engine.md."""
import hashlib
import json
import re

import extract
import hooks
import latin
import nftr
import textfmt

LINE = 232  # px of a message line: 240 draw, but the page icon needs the end of the last one
LINES, PAGE_Y = 4, 230  # lines on a message page, for a message at the usual y
CHOICE, CHOICES = 208, 6  # px of a choice line; lines in the choice box
BADGE = 34  # px of the "conclusion" badge a choice may carry ([c:00d9:...])
GLYPHS = 180  # letters on a page, choices included: the engine draws 192 glyphs a frame over both screens
ENTRIES = 212  # characters, spaces and line breaks on a page, choices included: the engine keeps 220
NAME = 64  # px reserved for a [name:N]: 8 letters (the name entry's cells) of the widest glyph, 8 px
BODY = 214  # px of an encyclopedia line
NAME_MARKS = "㌫㍊"  # in an encyclopedia body the game draws the player's surname and given name for these
PROFILE = 200  # px of a logic-diagram profile line
# px and lines of every other box; [n] and, in logic topics, # break the line. Shots: docs/boxes.tsv
BOX = {"logic_topic": (228, 2), "logic_slot": (150, 1), "question": (184, 1), "keyword": (144, 1),
       "occult_title": (156, 1), "sound_title": (100, 1), "sound_locked": (52, 1),"sound_condition": (132, 1),
       "sukima_title": (152, 1), "sukima_chapter": (56, 1), "sukima_name": (100, 1), "save_label": (100, 1),
       "chapter_label": (72, 1), "prompt": (184, 3), "button": (40, 1),
       "button_pair": (100, 1), "menu_help": (184, 1), "name_title": (100, 1), "name_prompt": (180, 1),
       "name": (NAME, 1), "db_label": (156, 1), "db_chapter": (160, 1), "notice": (184, 1), "notice_top": (134, 1),
       "notice_bottom": (164, 1)}
CODE = re.compile(r"(\[[^\]]*\])")
BREAKS = ("[n]", "[w]", "[p]", "[np]", "[e]")
KEYWORD_END = re.compile(r"\[var:[^\]]*\](\[[^\]]*\])*$")
MOVE = "[c:00d4:"  # moves the text elsewhere (the choice shown in episode 0's tutorial): a new line for the wrap


class Fit(ValueError):
    """The English does not fit its box."""


def keyword_width(arg, words):
    """[var:XXXX] draws keyword XXXX (little-endian id) between two fullwidth brackets."""
    ident = int.from_bytes(bytes.fromhex(arg), "little")
    return 24 + latin.text_width(words.get(ident, "        "))


def code_width(code, words):
    if code.startswith("[name:"):
        return NAME
    if code.startswith("[var:"):
        return keyword_width(code[5:-1], words)
    if code.startswith("[c:00d9:"):
        return BADGE
    return 0


def atoms(text, words):
    """Split at spaces: (pixels, text) of each unbreakable piece, a break code alone, or a space as None. The words of
    a [kw:N]...[/kw] stay on one line: the game marks them by counting back from the code after them."""
    out, piece, size, marked = [], "", 0, False
    for part in CODE.split(text):
        if part.startswith(("[kw:", "[/kw]")):
            marked = part != "[/kw]" and "=" not in part
        elif marked:
            piece += part
            size += latin.text_width(part)
            continue
        if part in BREAKS or part.startswith("[choice:") or part == "[/choice]":
            if piece:
                out.append((size, piece))
            out.append((None, part))
            piece, size = "", 0
        elif part.startswith(MOVE):
            if piece:
                out.append((size, piece))
            out.append((None, part))
            piece, size = "", 0
        elif part.startswith("[") and part.endswith("]"):
            piece += part
            size += code_width(part, words)
        else:
            for i, word in enumerate(re.split("( )", part)):
                if word == " ":
                    if piece:
                        out.append((size, piece))
                    out.append((0, " "))
                    piece, size = "", 0
                else:
                    piece += word
                    size += latin.text_width(word)
    if piece:
        out.append((size, piece))
    return out


def page_lines(head):
    """Lines that fit under a message's start command: its second value is the text's y, 21 less per line higher up."""
    y = int.from_bytes(head[-6:-4], "little")
    return max(1, LINES + (PAGE_Y - y) // 21)


def sentence_end(piece):
    text = CODE.sub("", piece)
    return bool(re.search(r"[.!?][\"')]*$", text)) and text not in ("Dr.", "Mr.", "Mrs.", "Ms.", "No.", "St.")


def short_rest(pieces, room):
    """What is left before the next break fills less than one line: alone on a page it looks like a mistake."""
    total = 0
    for size, piece in pieces:
        if size is None:
            break
        total += size or latin.SPACE
    return total < room


def wrap_message(text, words=None, line=LINE, lines=LINES):
    """Break a message's lines and pages. The choices have their own box on the other screen: at most CHOICES lines
    in all. Spaces that open a line the translator broke stay (they centre it)."""
    choices = "[choice:" in text
    out, x, row, room, gap = [], 0, 1, line, 0
    picked = None  # lines used in the choice box, None before the first choice

    def newline(code):
        nonlocal x, row, gap, picked
        x, gap = 0, 0
        if picked is not None:
            picked += 1
            out.append(code)
            return
        if code == "[n]" and row == lines:
            code = "[np]"
        out.append(code)
        row = 1 if code in ("[np]", "[p]", "[e]") else row + 1

    def turn(at):
        """The message again with the page turned in front of piece at."""
        head = "".join(p for _, p in pieces[:at]).rstrip(" ")
        rest = "".join(p for _, p in pieces[at + (pieces[at][1] == "[w]"):]).lstrip(" ")
        return wrap_message(f"{head}[np]{rest}", words, line, lines)

    pieces = atoms(text, words or {})
    soft, shut = [], False  # where `out` breaks a line only for want of room; the last piece ended in a keyword
    turned = 0  # first piece of this page
    ended, opened = None, 0  # piece after the page's last full sentence (from its second line on); first of this line
    for i, ((size, piece), (_, after)) in enumerate(zip(pieces, pieces[1:] + [(None, "")])):
        if size is None:
            # the player's press at a [w] may turn the page as well: better there than inside the next sentence
            ended = ended if piece == "[n]" else i if piece == "[w]" and row < lines else None
            opened = i + 1
            if piece in ("[np]", "[p]", "[e]") or piece == "[w]" and row >= lines:
                turned = i + 1
            if piece.startswith("[choice:"):
                if picked is None and x:  # the first choice starts where the message's last line ends
                    out.append("[n]")
                room, picked, x, gap = CHOICE, (picked or 0) + 1, 0, 0
                out.append(piece)
            elif piece == "[/choice]":
                out.append(piece)
            elif piece in ("[p]", "[e]") and picked is not None:
                out.append(piece)
            elif piece == "[n]" and after.startswith("[choice:"):
                x = 0
                out.append(piece)  # the choices are on the other screen: no page break in between
            elif piece.startswith(MOVE):
                x, gap = 0, 0
                out.append(piece)
            elif piece in ("[n]", "[w]") and row >= lines and picked is None and \
                    not any(width or code.startswith("[choice:") for width, code in pieces[i + 1:]):
                if piece == "[w]":  # only effects follow: they belong to this page, not to an empty one after it
                    out.append(piece)
            elif piece == "[w]" and row >= lines:
                newline("[np]")
            elif piece == "[n]" and row >= lines and ended is not None and not choices and \
                    any(width for width, _ in pieces[turned:ended]) and not sentence_end(pieces[i - 1][1]):
                return turn(ended)
            else:
                newline(piece)
            continue
        if piece == " ":
            gap += latin.SPACE
            continue
        if gap == latin.SPACE and x and (piece.startswith("[var:") or shut):
            gap = 0  # a keyword stands between fullwidth brackets, which bring half a cell of space of their own
        shut = bool(KEYWORD_END.search(piece))
        if size > room:
            raise Fit(f"{size} px word in a {room} px line: {piece}")
        page = max((n + 1 for n, code in enumerate(out) if code in ("[np]", "[p]", "[e]")), default=0)
        many = size and x and picked is None and not choices and crowded("".join(out[page:]) + " " + piece)
        if x and x + gap + size > room or many:
            if (row == lines or many) and picked is None and not choices:  # the page is full: turn it where it reads best
                at = ended if ended is not None else opened if many or lines > 2 and short_rest(pieces[i:], room) else None
                if at is not None and any(width for width, _ in pieces[turned:at]):
                    return turn(at)
            soft.append(len(out))
            newline("[np]" if many else "[n]")
            opened = i
            turned = i if row == 1 else turned
        out.append(" " * (gap // latin.SPACE))
        x, gap = x + gap + size, 0
        out.append(piece)
        if row >= 2 and sentence_end(piece) and after == " ":
            ended = i + 1
    if picked and picked > CHOICES:
        raise Fit(f"{picked} lines of choices, the box holds {CHOICES}")
    wrapped = "".join(company(out, soft))
    if any(crowded(page) for page in re.split(r"\[np\]|\[p\]", wrapped)):
        # shorter pages; above choices that leaves fewer of the message's lines on the screen with them
        if lines == 1:
            raise Fit(f"more than {GLYPHS} letters or {ENTRIES} characters on one page")
        return wrap_message(text, words, line, lines - 1)
    return wrapped


def company(out, soft):
    """No line of a single word at the end of a paragraph: the last word of the line above comes down to it. out: what
    wrap_message collected (spaces and pieces in turns); soft: the places of its own [n]."""
    out = list(out)

    def is_break(code):
        return code in BREAKS or code.startswith(("[choice:", MOVE)) or code == "[/choice]"

    def words(a, b):
        return [i for i in range(a, b) if CODE.sub("", out[i]).strip() or "[name:" in out[i] or "[var:" in out[i]]

    for at in reversed(soft):
        if out[at] != "[n]":
            continue  # a page turn
        end = next((i for i in range(at + 1, len(out)) if is_break(out[i])), len(out))
        start = next((i + 1 for i in range(at - 1, -1, -1) if is_break(out[i])), 0)
        above = words(start, at)
        pair = "".join(out[i] for i in above[-1:] + words(at + 1, end))
        size = latin.text_width(CODE.sub("", pair)) + 120 * len(re.findall(r"\[(?:name|var):", pair))
        if len(words(at + 1, end)) == 1 and len(above) >= 4 and out[above[-1] - 1] == " " and size < CHOICE:
            out[at], out[above[-1] - 1] = " ", "[n]"
    return out


def crowded(page):
    """More on the screen than the engine draws. A name or keyword counts as 12 letters."""
    text, codes = CODE.sub("", page), 12 * len(re.findall(r"\[(?:name|var):", page))
    return len(text.replace(" ", "")) + codes > GLYPHS or \
        len(text) + codes + page.count("[n]") + page.count("[w]") + page.count("[/choice]") > ENTRIES


def wrap_lines(text, line):
    """[n]-separated lines of a box that draws stored lines."""
    out = []
    for paragraph in text.split("[n]"):
        current, x = [], 0
        for word in paragraph.split(" "):
            marks = sum(word.count(mark) for mark in NAME_MARKS)
            size = latin.text_width("".join(c for c in word if c not in NAME_MARKS)) + NAME * marks
            if size > line:
                raise Fit(f"{size} px word in a {line} px line: {word}")
            if current and x + latin.SPACE + size > line:
                out.append(" ".join(current))
                current, x = [], 0
            x += size + (latin.SPACE if current else 0)
            current.append(word)
        out.append(" ".join(current))
    return "[n]".join(out)


def profile(text, jp):
    """A logic profile keeps its record's line count: short ones are filled with empty lines."""
    lines = []
    for paragraph in text.split("[n]"):
        part = wrap_lines(paragraph, PROFILE).split("[n]")
        if len(part) > 1 and " " not in part[-1] and " " in part[-2]:  # no lone last word: the one before joins it
            part[-2], word = part[-2].rsplit(" ", 1)
            part[-1] = f"{word} {part[-1]}"
        lines += part
    count = jp.count("[n]") + 1
    if len(lines) > count:
        raise Fit(f"{len(lines)} lines, the box holds {count}")
    return "[n]".join(lines + [""] * (count - len(lines)))


def fit(box, text, jp, words=None, lines=LINES):
    """The stored form of one English string. lines: of a message's page."""
    if box == "msg":
        text = wrap_message(text, words, lines=lines)
    elif box == "occult_body":
        text = wrap_lines(text, BODY)
    elif box == "logic_profile":
        text = profile(text, jp)
    else:
        room, rows = BOX[box]
        if jp.startswith("[n]") and not text.startswith("[n]"):  # the game puts the player's names before it
            raise Fit("must start with [n], as the Japanese does")
        parts = re.split(r"\[n\]|#" if box == "logic_topic" else r"\[n\]", text)
        if len(parts) > max(rows, jp.count("[n]") + 1):
            raise Fit(f"{len(parts)} lines, the {box} box holds {rows}")
        for part in parts:
            if latin.text_width(part) > room:
                raise Fit(f"{latin.text_width(part)} px in the {room} px {box} box: {part}")
    return latin.to_sjis(text)


def english():
    """{source: {id: English}} from script/*.tsv."""
    return {path.stem: {r["id"]: r["en"] for r in extract.read(path.stem) if r["en"]}
            for path in sorted(extract.SCRIPT.glob("*.tsv"))}


def apply(image, texts):
    """Put English into a build.Image: fonts, arm9 engine work, every text file. Raises Fit with every misfit.
    Returns {script key: {message id offset: [offset of each page]}} for tools/debug/view.py."""
    sources = textfmt.sources(image)
    row_ids = [row[0] & 0xFFFF for row in sources["keyword"].rows]
    words = {row_ids[int(key.split(":")[1])]: text for key, text in texts.get("keyword", {}).items()
             if key.endswith(":word")}
    errors, stored = [], {}
    for name, source in sources.items():
        repl, here = {}, texts.get(name, {})
        for entry in source.entries:
            if entry.id in here:
                try:
                    lines = page_lines(source.head(entry)) if entry.box == "msg" else 0
                    repl[entry.id] = fit(entry.box, here[entry.id], entry.jp, words, lines)
                    if entry.max and len(textfmt.encode(repl[entry.id])) > entry.max:
                        raise Fit(f"more than the {entry.max} bytes of its field")
                except Fit as error:
                    errors.append(f"{entry.id}: {error}")
        stored[name] = repl
    if errors:
        raise Fit(f"{len(errors)} strings do not fit\n" + "\n".join(errors[:40]))

    for key, name in textfmt.SCRIPTS.items():
        image.files[f"dat/{name}.dat"] = sources[name].build(stored[name])
    for name, (path, _) in textfmt.DATA.items():
        image.files[path] = sources[name].build(stored[name])
    for path, ink in latin.FONTS.items():
        image.files[path] = latin.patch_font(nftr.Font.parse(image.files[path]), ink).build()

    code = hooks.Arm9(image.arm9)
    arm9 = sources["arm9"]
    for entry, (offset, _) in zip(arm9.entries, arm9.spans):
        if entry.id not in stored["arm9"]:
            continue
        raw = textfmt.encode(stored["arm9"][entry.id])
        if entry.max:  # a field of a table, read in place
            code.raw[offset:offset + entry.max + 1] = textfmt.field(raw, entry.max + 1)
        else:
            code.string(hooks.RAM + offset, raw)
    image.arm9 = code.finish()
    return {key: sources[name].moved for key, name in textfmt.SCRIPTS.items()}


def write(path, data, moved):
    """Save a ROM and, beside it, where its messages went (tied to the ROM by its SHA-1)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.with_suffix(".moved.json").write_text(
        json.dumps({"sha1": hashlib.sha1(data).hexdigest(), "moved": moved}), encoding="utf-8")
