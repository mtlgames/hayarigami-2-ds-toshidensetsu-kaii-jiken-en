#!/usr/bin/env python3
"""The translator's form of a string, and back. script/*.tsv holds the build's codes; batches, pairs and chapter files
show this shorter form (tools/batches.py converts on read and write).

    [c1] [c2] ..      a run of effect codes ([c:..], [wait:..], [pause:..]): one alias a run
    [choice1] ..      [choice:XXXXXXXX]
    [v1=WORD]         [var:XXXX], the keyword the game draws there; the English writes [v1]
    [kw:N]word[/kw]   as stored
    ruby              dropped
    [n]               shown only where the Japanese breaks the line on purpose; the build wraps the rest"""
import functools
import re

RUN = re.compile(r"(?:\[(?:c|wait|pause):[^\]]*\])+")
CODE = re.compile(RUN.pattern + r"|\[choice:[^\]]*\]|\[var:[^\]]*\]")
RUBY = re.compile(r"\[/?rb[^\]]*\]")
MARK = re.compile(r"([^\[\]]*)\[kw:(\d+)=([^\]]*)\]")
SHORT_LINE = 14  # characters of an encyclopedia or profile line that ends early on purpose (a full one has 17-19)


def join_keyword(text):
    """word[kw:N=word] -> [kw:N]word[/kw]: with the ruby gone, the marked word is plain text before the code."""
    def turn(m):
        before, number, word = m.groups()
        return f"{before[:-len(word)]}[kw:{number}]{word}[/kw]" if word and before.endswith(word) else m[0]
    return MARK.sub(turn, text)


def reflow(text, box):
    """Drop the [n] that only wrap Japanese lines."""
    if box in ("occult_body", "logic_profile"):
        out = []
        lines = text.split("[n]")
        while lines and not lines[-1]:
            lines.pop()
        for i, line in enumerate(lines):
            out.append(line)
            following = lines[i + 1] if i + 1 < len(lines) else None
            if following is None:
                break
            ends = line == "" or following == "" or line[-1] in "。」』）！？" and len(line) <= SHORT_LINE
            if ends or box == "logic_profile" and i == 0:
                out.append("[n]")
        return "".join(out)
    if box != "msg" or "[e]" in text and "[choice" not in text:
        return text

    def turn(m):
        before, after = text[:m.start()], text[m.end():]
        if not before or before.endswith(("[n]", "】", "[w]")) or after.startswith(("[n]", "[choice", "　", "【", "・", "※")):
            return m[0]
        if after.startswith("「") or before.endswith("」"):  # a change of speaker, or from speech to narration
            return m[0]
        # two Latin words must not run together
        return " " if re.search(r"[ａ-ｚＡ-Ｚ]$", before) and re.match(r"[ａ-ｚＡ-Ｚ]", after) else ""
    return re.sub(r"\[n\]", turn, text)


@functools.lru_cache(None)
def aliases(jp):
    """[(alias, stored codes)] of a stored Japanese string, in order."""
    out, counts = [], {"c": 0, "choice": 0, "v": 0}
    for m in CODE.finditer(RUBY.sub("", jp)):
        kind = "choice" if m[0].startswith("[choice:") else "v" if m[0].startswith("[var:") else "c"
        counts[kind] += 1
        out.append((f"[{kind}{counts[kind]}]", m[0]))
    return out


def to_alias(text, table):
    pos = 0
    for alias, stored in table:
        at = text.find(stored, pos)
        if at < 0 and alias.startswith("[v"):  # the English may name two keywords the other way round
            at = text.find(stored)
        if at >= 0:
            text = text[:at] + alias + text[at + len(stored):]
            pos = at + len(alias)
    return text


def short(jp, box, word=lambda arg: "?"):
    """Stored Japanese -> translator's form. word: the keyword a [var:XXXX] argument draws."""
    text = to_alias(RUBY.sub("", jp), aliases(jp))
    for alias, stored in aliases(jp):
        if alias.startswith("[v"):
            text = text.replace(alias, f"{alias[:-1]}={word(stored[5:-1])}]", 1)
    return reflow(join_keyword(text), box)


def short_en(en, jp):
    """Stored English -> translator's form, with the aliases of its Japanese."""
    return to_alias(en, aliases(jp))


def expand(en, jp):
    """Translator's English -> stored form."""
    table = dict(aliases(jp))
    return re.sub(r"\[(c\d+|choice\d+|v\d+)(?:=[^\]]*)?\]", lambda m: table.get(f"[{m[1]}]", m[0]), en)
