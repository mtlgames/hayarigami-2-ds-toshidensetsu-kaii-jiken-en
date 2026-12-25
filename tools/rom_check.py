#!/usr/bin/env python3
"""Check the built ROM file against the dump and the script tables.

    python -X utf8 tools/rom_check.py [ROM]     (default build/hayarigami2_en.nds; build it first)

- only the files the translation edits differ from the dump, and in arm9 only the patched words, the pointers of moved
  strings and the autoload list; everything outside the files (header, arm7, overlays, banner) as the build may touch it
- every string of script/*.tsv is in the ROM as the build wraps it, codes included
- no Japanese is left in any string the game draws"""
import argparse
import re
import struct
import sys
from pathlib import Path

import build
import extract
import gfx
import hooks
import insert
import textfmt

sys.stdout.reconfigure(encoding="utf-8")
WRITING = re.compile("[\u3041-\u30ff\u3400-\u9fff\uff66-\uff9f]")
RUBY = re.compile(r"\[rb:[^\]]*\]")


class EnglishLogic(textfmt.Logic):
    WRITING, SHORTEST = re.compile("[A-Z][A-Za-z' -]{2}"), 16


def translated_files():
    names = {f"dat/{name}.dat" for name in textfmt.SCRIPTS.values()} | {path for path, _ in textfmt.DATA.values()}
    names |= set(insert.latin.FONTS)
    for name in {path.name.split(".")[0] for path in gfx.ART.rglob("*.png")}:
        names |= {f"g2d/{name}.txp", f"g2d/{name}.NSCR"}
    return names


def files(dump, rom):
    if list(dump.files) != list(rom.files):
        return ["the file table differs from the dump's"]
    allowed = translated_files()
    return [f"{path} differs from the dump and is not a translated file" for path in dump.files
            if path not in allowed and dump.files[path] != rom.files[path]]


def outside(dump, rom):
    """Parts of the cartridge no translation touches."""
    parts = {"arm7": "arm7", "arm9 overlays": "arm9OverlayTable", "arm7 overlays": "arm7OverlayTable",
             "banner": "iconBanner", "name": "name", "game code": "idCode"}
    return [f"{label} differs from the dump" for label, field in parts.items()
            if getattr(dump.rom, field) != getattr(rom.rom, field)]


def arm9(dump, rom, source):
    """Changed words of the image outside what hooks.py edits."""
    old, new, end = dump.arm9, rom.arm9, hooks.LIST
    allowed = {address - hooks.RAM & ~3 for address in hooks.PATCHES} | {hooks.PARAMS, hooks.PARAMS + 4, hooks.ARENA_LO,
                                                                         build.STATIC_END}
    for address, (_, data) in hooks.DATA.items():
        allowed |= set(range(address - hooks.RAM & ~3, address - hooks.RAM + len(data), 4))
    moved = set()
    for entry, (offset, stop) in zip(source.entries, source.spans):
        if entry.max:
            allowed |= set(range(offset & ~3, offset + entry.max + 1, 4))
        else:
            moved.add(hooks.RAM + offset)
    bad = []
    for at in range(0, end, 4):
        a, b = struct.unpack_from("<I", old, at)[0], struct.unpack_from("<I", new, at)[0]
        if a != b and at not in allowed and not (a in moved and b >= hooks.BASE):
            bad.append(f"arm9:{at:x} was {a:08x}, is {b:08x}")
    return bad


def block(raw):
    """The extra code block of the built arm9: the third autoload entry's data (hooks.py puts it before the list)."""
    start = struct.unpack_from("<I", raw, hooks.PARAMS)[0] - hooks.RAM
    return raw[hooks.LIST:start]


def strings(dump, rom, source, built):
    """(problems, strings checked): each text in the ROM is what the build should have stored."""
    bad, count = [], 0
    english = insert.english()
    rows = [row[0] & 0xFFFF for row in source["keyword"].rows]
    words = {rows[int(key.split(":")[1])]: text for key, text in english["keyword"].items() if key.endswith(":word")}
    extra = block(rom.arm9)
    for name, table in source.items():
        texts, expected = english.get(name, {}), []
        for entry in table.entries:
            text = texts.get(entry.id)
            if text is None:
                expected.append((entry.id, entry.jp))
                continue
            lines = insert.page_lines(table.head(entry)) if entry.box == "msg" else 0
            stored = insert.fit(entry.box, text, entry.jp, words, lines).replace("[np]", "[p][np]")
            expected += [(entry.id, page) for page in stored.split("[np]")]
        if name == "arm9":
            found = []
            for entry, (offset, _) in zip(table.entries, table.spans):
                if entry.max:
                    raw = rom.arm9[offset:offset + entry.max + 1].split(b"\0")[0]
                else:
                    want = struct.pack("<I", hooks.RAM + offset)
                    at = next(i for i in range(0, hooks.LIST, 4) if dump.arm9[i:i + 4] == want)
                    pointer = struct.unpack_from("<I", rom.arm9, at)[0]
                    raw = textfmt.cstr(extra, pointer - hooks.BASE) if pointer >= hooks.BASE else \
                        textfmt.cstr(rom.arm9, pointer - hooks.RAM)
                found.append(textfmt.decode(raw))
        else:
            found = [entry.jp for entry in built[name].entries]
        expected = [(key, textfmt.decode(textfmt.encode(text)) if name == "arm9" else text) for key, text in expected]
        if len(found) != len(expected):
            bad.append(f"{name}: {len(found)} strings in the ROM, {len(expected)} expected")
        for (key, text), now in zip(expected, found):
            count += 1
            if plain(text) != plain(now):
                bad.append(f"{key}: the ROM holds {now[:80]!r}, expected {text[:80]!r}")
            if WRITING.search(RUBY.sub("", now)):
                bad.append(f"{key}: Japanese left: {now[:80]}")
    return bad, count


def plain(text):
    """The same bytes can be read with or without a keyword's mark around its word."""
    text = re.sub(r"\[kw:(\d+)=[^\]]*\]", r"[kw:\1]", re.sub(r"\[kw:(\d+)\]([^\[]*)\[/kw\]", r"\2[kw:\1]", text))
    return textfmt.decode(textfmt.encode(re.sub(r"\[[^\]]*\]", "", text))) + "".join(re.findall(r"\[[^\]]*\]", text))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", nargs="?", type=Path, default=build.OUT)
    a = ap.parse_args()
    dump, rom = build.Image(build.ROM.read_bytes()), build.Image(a.rom.read_bytes())
    source = textfmt.sources(dump)
    built = {name: textfmt.Script(rom.files[f"dat/{name}.dat"], key) for key, name in textfmt.SCRIPTS.items()}
    built |= {name: (EnglishLogic if name == "logic" else cls)(rom.files[path])
              for name, (path, cls) in textfmt.DATA.items()}
    bad = files(dump, rom) + outside(dump, rom) + arm9(dump, rom, source["arm9"])
    wrong, count = strings(dump, rom, source, built)
    bad += wrong
    print("\n".join(bad[:60]))
    print(f"{count} strings checked in {a.rom.name}, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
