# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, not started (phases 0-7 passed). Last build: `build/hayarigami2_en.nds`.
- **Phase 7:** `docs/polish.md` is ticked. A reviewer's `id<TAB>fix` line can name the wrong id (two such fixes had
  overwritten other lines); in phase 8, compare what a screen says with its Japanese, not only its layout.
  The phase 7 review's three Important findings are fixed (stalker's letter `bg1270` redrawn, names reserved at
  64 px, glossary and D14 wording); its Minor notes (check.py/rom_check.py guards, a few wording and doc items) are open.
- **How phase 6 ran:** `tools/batches.py` cuts `script/*.tsv` into `work/tl/bNNN.tsv` (b001-b213; the map is below).
  Translators (`translate-retro-game:translator`, default model: a blinded pilot beat sonnet 27 scenes to 9) take 4-5
  consecutive batches: "Read docs/translator-brief.md and follow it for batches ...". Then `batches.py check`, `merge`,
  `pairs ... --out work/review/rNN.txt`, a reviewer agent on two pairs files, its Critical/Important lines into
  `work/tl/fix_rNN.tsv` and `batches.py fix`, the Minors into `docs/polish.md`. New terms go into `glossary.md`
  between waves, then `batches.py terms`. Never `merge --overwrite` a reviewed batch: it undoes the fixes.
- **Batches:** b001-b004 menus and keywords, b005 prologue, b006-b037 episode 0, b038-b075 episode 1, b076-b107 episode 2,
  b108-b147 episode 3, b148 Domyoji, b149-b163 Kagome, b164-b174 Kogure, b175-b176 Hitomi (new story), b177-b189 Yuuka,
  b190-b194 logic diagrams, b195-b209 database, b210-b213 interludes. What is merged: `en` filled in `script/*.tsv`.
- **Graphics text:** `tools/gfx.py` (export, check, show) puts `gfx/out/**/IMAGE.CELL.png` into the ROM; the build applies
  them. Done: 200 database headers (`tools/gfx_terms.py`), 105 name plates (`tools/gfx_plates.py`). Groups for the
  graphics agents (`docs/graphics-brief.md`, `work/gfx/<group>.txt`): banners, places, menu, screens, credits. To set up
  after them: title menu and logo (tit001, tit003, ci6999), scene art (second table of `docs/re/graphics.md`).
- **After that:** story pass per chapter (`batches.py chapters`, skill `qa_gate.py`), then phase 7.
- **For later phases:** the warp patches arm9 addresses (`docs/re/debug.md`); don't move that code. Save-editor unlock
  flags (chapters, sound room, database) are not mapped; `NODES=1` in `warp.lua` unlocks them in RAM instead. The
  underline cursor of the name entry is as wide as a kanji (graphics, `name00x`). Database pop-ups cut titles past
  144 px with "…", as in Japanese. `ep0:f8d0` is the only message with an if-block (`[c:006a..]..[c:006b]`): its two
  endings are laid out by hand.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
