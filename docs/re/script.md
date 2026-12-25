# Scenario bytecode and text encoding

Files: `dat/episode0-3.dat`, `dat/ex_*.dat`, `dat/opening.dat`, `dat/sukima.dat` (all LZ10 in NitroFS).
Reader: `tools/scriptdat.py`; dumps: `python -X utf8 tools/unpack.py` -> `work/unpack/`.

## Encoding (verified: decoded Japanese is fluent, and `opening.dat` 『友達の友達程度の間柄において… and
『奇怪で魅力的な、… are the lines the game shows after New Game -> prologue)

- Text is **Shift-JIS with every byte XORed with 0xFF**. A few single-byte ASCII characters occur (space = `DF`).
- A text run ends at `00` (terminator/padding) or at the `FF` of the next command; runs start on even offsets.
- About 85,000 text runs, 76,000 unique, 1.1 M characters (ruby and repeated lines included).

## File layout (verified on every file: each label offset lands on a command boundary)

- `u32 start`, `u32 count`, then `count` pairs `(u32 label id, u32 file offset)`; code follows.
- Each label points at `FF 0C 01 00` + the same id (opcode 0001). Offsets are absolute in the decompressed file,
  so **every insert that changes a length must rewrite this table**.
- Jumps go by label id (verified: all 3,263 `0065 u32` targets are labels of the same file, `tools/recon_check.py`).
  Command args that happen to equal an offset look like coincidences (colour arguments of 0193 and a few others);
  whether `dat/*.tre` or `story.did` hold offsets into these files is **not yet checked** (phase 4).
- `episode1.dat` / `episode3.dat` have one extra pair with offset 0 and 8 bytes of junk before the first command.

## Command format (verified: parses every file; 2 bad spots in opening.dat)

`FF len opcode_lo opcode_hi args...`, `len` counts the 4 header bytes and is even. 117 opcodes are used.

## Opcodes that matter for text

| Opcode | Meaning | Args | State |
|---|---|---|---|
| 0001 | label | u32 id, u32 | verified |
| 0003 / 0004 | message start / end | start: `00 00 e6 00` + u16 number | guess (surrounds every message) |
| 00CC | line / page break inside a message | `0000` next line, `0103` wait and new page, `0100`, `0003` | guess |
| 00CA | pause mid-line | u32 | guess |
| 00C9 | wait | u16 frames | guess |
| 00D0 .. 00D1 | ruby: 00D0 carries the reading, the text between is the base | u8 length, XOR text, NUL | verified (readings match the kanji) |
| 00D5 | protagonist name inserted | u16 which | guess (`「` 00D5 `くん……」`) |
| 07D1 | variable string inserted (rank/name) | u16 id | guess |
| 07DD | keyword (99 distinct words, inline) | u16 size?, u8 length, XOR text | guess |
| 0074 .. 0075 | one choice option | u16 id, u16 flag; text between | guess (choice lists read as options) |
| 0072 / 0073 | branch per choice | u32 index | guess |
| 051E | system question in a box (「これで決定でよろしいですか？」, 「セーブしますか？」) | u16 length, XOR text | verified decode |
| 0579 / 057A / 057B | logic-diagram slot with a placeholder string | XOR text in 0579 | guess |
| 0321 / 0322 | flags | | guess |

## Other text (see text-sources.md)
