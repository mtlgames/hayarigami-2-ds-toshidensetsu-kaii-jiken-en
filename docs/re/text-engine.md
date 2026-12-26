# Text engine and the English patches

Code: `asm/vwf.s` (routines), `tools/hooks.py` (patch table, extra block, string relocation), `tools/insert.py`
(wrapping and limits), `tools/latin.py` + `fonts/latin.txt` (glyphs). Everything here was seen in the emulator on a
marker or measuring build unless it says "static" (read from the disassembly only).

## Extra code block

`hooks.py` adds a third autoload entry at 0x02110920, the end of .bss and the start of the main arena. crt0 copies
the block there at boot, and the arena start (literal at 0x020528B8) moves up by its size. It holds the hook code,
then every relocated system string. Nothing already in arm9 moves, so the warp's addresses (`debug.md`) stay valid.

## Message box

- Text starts at x 8, 20 px a line, first line at y = header value - 108. Header `0003`: u16 0, u16 y, u32 read number.
- y 230 gives 4 lines; 21 less per extra line (143 = 8 lines).
- A line holds 232 px; the page icon needs about 12 px after the last one, and still fits.
- Choices are drawn in their own box on the bottom screen: 208 px, 6 lines in all, and `[c:00d9:0800]` draws a 34 px
  badge after the text.
- Limits the wrap respects by starting a new page: 220 characters and codes in the message array (static: the add
  routine drops the rest) and 192 glyph records a frame.
- The game advances every character by the font's cell width; `char_width` returns the glyph's own width and halves
  the typing delay for ASCII, which has about twice the letters.

Two ASCII letters in a row are read as one 16-bit unit (NITRO SDK). `next_unit` gives the same split everywhere.

## Menu strings

`string_width` (0x02022B08) and `draw_string` (0x020223B8) are replaced whole; both read at most 64 bytes, as before.
0x02013F74 and 0x02015DEC use the font's cell width as the *height* of a choice row: leave them alone.

Six places took "6 px a byte" to centre a string or size its canvas: `six_pixels` stands in for their `strlen` and
returns the true width in 6 px units (database pop-up, sound room list and monitor, side-story subject).

Names print given name first in the save slot, the side-story subject and the name confirmation (decision D1). In the
script it is up to the translation: `[name:0]` is the surname, `[name:1]` the given name.

Database articles carry no commands. Their drawing routine (0x020367B4) puts the player's surname in place of `㌫`
(0x876C) and the given name in place of `㍊` (0x876D): articles 17, 19, 43 and 108. The English keeps the two marks, and
the wrap reserves `NAME` px for each (`insert.NAME_MARKS`).

## Strings that are not passed by pointer

`arm9:6b4e8` is copied into the save by a 14-byte loop, so it is written in place and limited to 14 bytes
(`textfmt.COPIED`). `tools/debug/inline_reads.py` looks for others and found none.
`arm9:6a304` to `6a31c` are compared with the player's name (static: an Easter egg): spell them as the player would
type them.

## Name entry

RAM block 0x02102C2C: +2 page, +6 cells, +8 the cells (u16 each), +0x9C cursor, +0xA0 key just picked. The code always
handled one-byte letters and up to 15 cells. The build sets 8 cells of 11 px (were 5 of 18), opens on the letters page
and replaces that page's full-width letters with ASCII, capitals first. A name is 8 letters at most, and the wrap
reserves 48 px for one. The kana and kanji pages still work.

## Logic diagram

`07D8 n` picks a file's diagram; parts appear when the story flag of their keyword or label is set. Y cycles the
modes: free cursor, keyword slots (A opens the keyword list, with the topic bar below), notes (A opens a profile).
X confirms the board and raises the yes/no question. Records of `Logic.dat` topics are 45 bytes.

## Not text

- `dat/Selecter.dat`, the 16-byte short titles: no reader found among the functions that use the chapter table (static).
  The 32-byte titles are text: the database list draws them (`script/chapter.tsv`); the scenario select uses graphics.
- Keyword readings: kana printed over a name; dropped once the keyword is translated.
- `arm9:69844`: a file-error format that is never drawn. Digits, separators and blanks the code counts with.
- `arm9:6b46c` ("yes no") is measured, never drawn: it sets the pop-up's smallest width.

## Boxes

`docs/boxes.tsv` lists every group, its width and its shot; `tools/insert.py` enforces the widths. To measure again:
`python -X utf8 tools/debug/measure.py` (every string filled to its budget, one shot per box).
The database pop-up cuts a title past 144 px and adds its own "…", in Japanese too. Unlocked track names scroll in the
sound room's list. Fixed fields: track titles 19 bytes, side-story titles 31, logic topics 45, database titles 69.
