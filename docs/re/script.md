# Scenario bytecode and text encoding

Files: `dat/episode0-3.dat`, `dat/ex_*.dat`, `dat/opening.dat`, `dat/sukima.dat` (all LZ10 in NitroFS).
Reader: `tools/scriptdat.py`; codec and rebuild: `tools/textfmt.py` (`Script`); dumps: `tools/unpack.py`.

## Encoding (verified: decoded Japanese is fluent, and `opening.dat` 『友達の友達程度の間柄において… and
『奇怪で魅力的な、… are the lines the game shows after New Game -> prologue)

- Text is **Shift-JIS with every byte XORed with 0xFF**. A few single-byte ASCII characters occur (space = `DF`).
- Commands and text runs start on **multiples of 4**; both are zero-padded to the next one. A run whose length is a
  multiple of 4 has no NUL: the next command's `FF` ends it. (Verified: every file roundtrips through this rule.)
- About 85,000 text runs, 1.12 M characters (ruby and repeated lines included).

## File layout (verified on every file: each label offset lands on a command boundary)

- `u32 start`, `u32 count`, then `count` pairs `(u32 label id, u32 file offset)`; code follows.
- Each label points at `FF 0C 01 00` + the same id (opcode 0001). Offsets are absolute in the decompressed file,
  so **every insert that changes a length must rewrite this table** (`Script.build` does).
- Jumps go by label id (verified: all 3,263 `0065 u32` targets are labels of the same file).
- `dat/*.tre` and `dat/story.did` hold label ids and message numbers, **no file offsets** (scan: no `.tre` word
  equals a label offset; `story.did` starts with the message count, 30,063, then per-message records). Guess that
  `story.did` is the read-message index; it does not need rewriting.
- `episode1.dat` / `episode3.dat` have one extra pair with offset 0 and 8 bytes of junk before the first command.

## Command format

`FF len opcode_lo opcode_hi args...`, `len` counts the 4 header bytes; the next item starts at the next multiple of
4 (`len` is odd in the two name prompts of opening.dat). 117 opcodes are used.

## Extracted strings

| Box in `script/*.tsv` | What | Where |
|---|---|---|
| msg | one message: from after its 0003 to its 0004. Id `<key>:<offset of the 0003>`, the string viewer's id | all files |
| question | 「これで決定でよろしいですか？」 etc.: opcode 051E, u16 byte length, string, NULs to 4 | |
| logic_slot | opcode 0579, u32, string, NUL | |
| name_prompt | opcode 03E9, 8 bytes, string, NUL (odd `len`) | opening |

Two messages (ep3, new) are timed choices that run on across labels; `Script.build` remaps a label inside one to
the same 0001 command in the new bytes.

## Codes in message strings

| Code | Opcode | Meaning | State |
|---|---|---|---|
| `[n]` | 00CC `0000` | next line | guess (lines are hand-broken) |
| `[w]` | 00CC `0100` | wait, then continue on a new line | guess |
| `[p]` | 00CC `0103` | wait, new page | guess |
| `[e]` | 00CC `0003` | end of a choice list | guess |
| `[rb:reading]base[/rb]` | 00D0 / 00D1 | ruby; drop both codes in English | verified (readings match) |
| `[kw:N]word[/kw]` | 07DD after the word | keyword N marks the words just drawn; its string repeats them | verified layout, effect guessed |
| `[kw:N=word]` | 07DD elsewhere | same, after a ruby base | |
| `[name:0]`, `[name:1]` | 00D5 | protagonist's surname / given name | verified (default names shown in the string viewer) |
| `[var:XXXX]` | 07D1 | variable string | guess |
| `[choice:XXXXXXXX]` ... `[/choice]` | 0074 / 0075 | one choice option (u16 id, u16 flag) | guess |
| `[wait:N]`, `[pause:XXXXXXXX]` | 00C9 / 00CA | wait N frames / pause mid-line | guess |
| `[c:OOOO:args]` | any other | effects, sound, timed-choice jumps: keep as they are, in place | |
| `[x:HHHH]` | - | a byte pair with no roundtripping character | none found yet |

The English may place `[n]` (and, if the engine takes extra pages, `[w]` / `[p]`) freely; that is phase 5's to
confirm.

## Other text (see text-sources.md)
