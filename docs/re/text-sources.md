# Text outside the scenario, fonts, code and ROM layout

## Text files

| Source | Encoding | Holds | State |
|---|---|---|---|
| `dat/Logic.dat` (100,360 B unpacked) | XOR 0xFF SJIS | logic diagrams: profiles and topic options (996 strings) | layout verified by rebuild + reparse |
| `dat/OccultFile.dat` (191,856 B) | XOR 0xFF SJIS | urban-legend encyclopedia (200 entries) | layout verified by rebuild + reparse |
| `dat/Selecter.dat` (800 B) | XOR 0xFF SJIS | chapter titles on the scenario select | verified roundtrip |
| `dat/keyword.dat` (18,966 B) | **plain** SJIS | keyword list (432 words, 119 readings) | layout verified by rebuild + reparse |
| `arm9.bin` | **plain** SJIS, NUL-terminated | system prompts, menus, default names, unlock conditions, sound-room titles (171 strings) | verified roundtrip |
| `dat/*.tre`, `dat/story.did` | - | flow-chart data (`TRE1`) and story index: no Japanese strings, no script offsets | scan only |
| `arm7.bin`, `sound/sound_data.sdat` | - | no text | scan only |

Extractor: `tools/extract.py` -> `script/*.tsv`; parsers in `tools/textfmt.py`; checks in `tests/test_extract.py`
(byte roundtrip, rebuild with longer strings, no Japanese left outside the extracted ranges).

## Layouts

- **Logic.dat**: u32 count (8), `(u32 id, u32 offset)` per section (one diagram each; the first two are identical).
  Section: header, then records; **every non-zero u32 from section+0x10 to the first record is a record's absolute
  offset**. Profile record: u16 id, u16 lines (4 or 5), that many NUL-ended strings, padded with 1-4 zeros to 4.
  Topic record: u8 id, u8 slots, u16 0, slots of 0x30 bytes (u16 label id, 46-byte string). Other records are
  diagram layout, no text. Which box draws which line is phase 5's.
- **OccultFile.dat**: u32 count, `(u32 id, u32 offset)`. Record: u16 category, id, 1, body lines; 70-byte title;
  14 bytes of other data; body lines NUL-ended; padded to 4.
- **Selecter.dat**: u32 count, offsets; records of 0x4C: title 32 bytes, short title 16 bytes, other data.
- **keyword.dat**: u32 count; per keyword 7 u32: (u16 id, u16 word bytes), word offset, category, (u16, u16 reading
  bytes), reading offset, reading offset, flags. Strings NUL-ended, padded to 2. The last 412 bytes of the file
  repeat the pool's end and nothing points at them.
- **arm9**: strings reached by a 32-bit pointer in 0x69800-0x6F000, plus two tables with none (sound-room titles:
  30 records of 24 bytes at 0x64178 with a 20-byte title, 16 of 40 bytes at 0x644A8 with a 32-byte title).
  0x6B6B0-0x6E250 is the name-entry kana/kanji grid: data for the Japanese keyboard, not extracted (an English
  name entry is engine work), except the two prompts stored inside it.
  `tools/textfmt.py` only rewrites arm9 strings in their own slot; longer ones need relocation.

## Compression

- NitroFS `.dat/.tre/.did` and most `g2d` files: **LZ10** (verified, ndspy).
- `g2d` also uses BIOS **Huffman** (0x24/0x28) and **RLE** (0x30), sometimes stacked (verified: all 1,234 `.txp`
  render through `tools/ndsgfx.py`).
- `arm9.bin` is **BLZ** compressed (`ndspy.codeCompression`): 292,240 -> 456,632 B. Module params at arm9
  offset 0xBA0 (`compressed_static_end` = 0x02047590). No overlays. Runtime address of a decompressed offset is
  0x02000000 + offset below the autoload blocks (guess until a hook proves it).

## Writing it back (`tools/build.py`, verified by `tests/test_identity.py`)

- LZ10: greedy longest match, **farthest** one, distance 2..4096, no padding (`tools/lz10.py`) reproduces all 1,077
  blobs byte for byte. ndspy's `lz10.compress` reproduces none.
- BLZ: ndspy's compressor differs from the dump in one footer byte, unpacks the same and boots. A changed arm9 needs
  `compressed_static_end` (arm9 offset 0xBB4) set to its new end; `build.pack_arm9` does that.
- The image: `tools/ndsrom.py` (the skill's) is byte-exact with this dump.
- The build keeps the dump's bytes for every blob whose unpacked content is unchanged.
- Huffman and RLE graphics have no compressor yet (phase 7, if a redraw of one is re-imported in its own type).
- Growing the **unpacked** arm9 is not solved: bytes appended to the image land after the autoload blocks, which
  crt0 expects at fixed offsets. Text that outgrows its slot in arm9 needs another home (phase 5).

## Fonts (`g2d/font_*.NFTR`, verified by parsing; which screen uses which is a guess)

| Font | Cell | Glyphs | ASCII present | Use |
|---|---|---|---|---|
| font_00 (LZ10) | 12x13, 3bpp, SJIS | 3,622 | space `* /` digits `\` a-z, **no A-Z** | guess: dialogue |
| font_01 | 12x12, 1bpp, SJIS | 3,494 | full 0x20-0x7E, 6 px advance | guess: menus |
| font_ruby | 6x6, 1bpp | 173 | `* -` | ruby |

Fullwidth A-Z/a-z exist (CMAP 824F-83D6). Every font has a CWDH width table; whether the renderer honours
advance widths is the phase-5 question.

## ROM layout

- 64 MB cart, used size 0x3F421A0: **777,824 B free**; the image can grow to 128 MB if English needs it.
- Save backup and the debug tool: not looked at yet (phase 2).

## Earlier work

No earlier patch, table or tool is in the repo. One web search (2026-12-26) found no English patch or tool for this
game, so names follow official English where it exists, else Hepburn (D2).
