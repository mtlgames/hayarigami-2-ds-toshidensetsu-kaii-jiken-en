# Text outside the scenario, fonts, code and ROM layout

## Text files

| Source | Encoding | Holds | State |
|---|---|---|---|
| `dat/Logic.dat` (100,360 B unpacked) | XOR 0xFF SJIS, NUL-terminated, header of `(u32 id, u32 offset)` | logic diagram: character names, profiles, options (~19k chars) | decode verified, layout not |
| `dat/OccultFile.dat` (191,856 B) | XOR 0xFF SJIS, zero-padded fixed fields | urban-legend encyclopedia (~83k chars) | decode verified, layout not |
| `dat/Selecter.dat` (800 B) | XOR 0xFF SJIS, fixed records of 0x4C | chapter titles on the scenario select | decode verified |
| `dat/keyword.dat` (18,966 B) | **plain** SJIS, fixed fields | keyword list | decode verified |
| `arm9.bin` | **plain** SJIS, NUL-terminated | system prompts, menus and help lines, title names, unlock conditions, name-entry kanji table (about 0x64300-0x6EDC0 in the decompressed image) | decode verified |
| `dat/*.tre`, `dat/story.did` | - | flow-chart data (`TRE1`) and story index: no Japanese strings found, plain or XORed | scan only |
| `arm7.bin`, `sound/sound_data.sdat` | - | no text | scan only |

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
  crt0 expects at fixed offsets. Text that outgrows its slot in arm9 needs another home (phase 4/5).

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
