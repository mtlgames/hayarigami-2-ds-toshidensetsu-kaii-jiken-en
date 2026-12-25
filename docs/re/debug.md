# Debug tool: warp, string viewer, save editor

All addresses are for the decompressed arm9 of the dump in `rom.sha1`.

## Script interpreter (verified: the warp and viewer work through it)

| What | Address |
|---|---|
| pointer to the loaded script file | 0x0207B21C |
| script contexts, 10 of 0x1A0 bytes | 0x0207B220 |
| context: label id / label offset / pc from the label | +0x08 / +0x0C / +0x14 |
| load script file `r0` (0 opening, 1-4 episode0-3, 5-9 ex_kagome, kogure, yuuka, domyouji, newstory, 10 sukima) | 0x02017854 |
| start the main script at label `r0` | 0x02033820 |
| file-name pointer table | 0x02063C7C |

The command being run is at `[0x207B21C] + ctx[0xC] + ctx[0x14]`.

## Warp (`tools/debug/warp.lua`)

New Game -> prologue runs a menu handler at 0x02039400 that loads file 0 and label 1. The warp rewrites three
instructions in RAM before it runs (frame 100):

| Address | Was | Becomes |
|---|---|---|
| 0x02039418 | `mov r0, #0` | `mov r0, #file` |
| 0x02039430 | `ldrb r0, [r0, #0x44]` | `mov r0, #file+1` (state bits 9..12) |
| 0x02039444 | `ldr r0, [r0, #0x30]` | `ldr r0, [r4, #0x2c4]` (state label, which the warp writes) |

DeSmuME's exec hooks don't fire under the headless fork's JIT, so no hooks are used. The JIT also crashes
(0xC0000005) on the logic-diagram screens and a few others; `regen.py` reruns those under the interpreter.

Scenes (`tools/debug/scenes.tsv`, from `scenes.py`): every chapter (label thousands), endings (labels x990+),
a logic diagram per file that has one, the staff roll (`ep3_6001`, `new_7000`), the prologue and sukima labels,
and every menu.

A warp past a file's first chapter also writes `07DC` and `07D8 <file+1>` in front of the label, as that chapter does:
without them the logic-diagram screens load a file that does not exist and hang, on the dump too.

Other `--var` settings of `warp.lua`:

- `AFTER='keys:frames;...'`: input once the scene is reached (`-` = none, `t30,20` = touch). `--route-str` runs before
  the warp's own presses, so it can't be used for this.
- `NODES=1`: every story flag reads as set (0x0200AE5C returns 1): unlocks the logic diagram's parts, the scenario
  select, side stories and database entries. Use it with `--debugger`.
- `VIEW='ep0:34a0'`: the string viewer's hook, below.

To try many inputs on one screen, save a state there (`--state-out`) and branch from it (`--state-in`).

## String viewer (`tools/debug/view.py`)

A string id is `<file>:<hex offset of the message's 0003 command>`. Inside a scene, the viewer writes a page break
(`00CC 0103`, `0004`) into the 10 bytes before the message in RAM, points context 0 there and presses A twice.

## Save layout (8 KB backup; verified: an edited save loads through Continue)

| Offset | Holds |
|---|---|
| 0x0000 | system block, 0x1130 bytes; starts `FOAF2 SYSTEM DATA` |
| 0x1130 | u32 CRC of the system block |
| 0x1134 + n * 0x31C | slot n (0-2): 0x318 bytes of game state (RAM 0x02079884), then its u32 CRC |

CRC is CRC-16/GENIBUS (poly 0x1021, init 0xFFFF, final XOR 0xFFFF).

| State offset | Holds | State |
|---|---|---|
| +0x000 | u16 0x00C9 (slot in use) | verified |
| +0x204, +0x224 | two 0x20-byte strings shown in the slot list | guess |
| +0x2C4 | u32 current label id | verified |
| +0x2D0 | bits 9..12 = script file + 1 | verified |

`tools/debug/save.py BASE OUT --scene ep2_30001` moves a game-written save to another chapter. BASE is the save the
`menu_saved` scene writes (`work/states/_run/menu_saved/hayarigami2.dsv`). Unlock flags (chapters, sound room,
database entries) are not mapped yet.
