# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| script.md | scenario bytecode, text encoding, label table, opcodes, message codes | encoding and layout verified by roundtrip; most opcode meanings guessed |
| text-sources.md | other text files and their layouts, arm9, compression, fonts, ROM space, earlier work | layouts verified by rebuild; usage guessed |
| text-engine.md | message box, menu strings, name entry, limits, the English patches | seen in-game on marker and measuring builds unless marked static |
| graphics.md | every image with Japanese lettering | static sweep of all 1,234 g2d images |
| debug.md | script interpreter state, warp, string viewer, save layout | verified by `tools/debug/regen.py` |
