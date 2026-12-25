# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started (phase 5 engine work and width gate passed 2026-12-26). Last build:
  `build/hayarigami2_en.nds`: English engine patches, no English text yet; smoke passes.
- **Done:** phases 0-5. Recon and engine notes: `docs/re/`. Debug warp, viewer and save editor: `docs/re/debug.md`
  (`tools/debug/regen.py`, 129 scenes, about 15 min). Text: `tools/extract.py` -> `script/*.tsv` (32,091 strings; id,
  box, jp, en, max). Build: `tools/build.py` applies the `en` column through `tools/insert.py`, which wraps messages,
  adds pages and refuses text that does not fit. Engine: proportional font, name entry with 8 Latin letters, given name
  before surname in menus (`docs/re/text-engine.md`). `tools/boxes_check.py` is the width gate over `docs/boxes.tsv`.
- **Next:** phase 6. Copy the skill's `batches.py` into `tools/` and fit its ADAPTER to the codes in
  `docs/re/script.md`; fill `glossary.md` (characters, places, terms; names are 8 letters at most in the `name`
  group); translate in batches with a reviewer pass and a story pass; redraw the graphics text of `docs/re/graphics.md`
  (about 500 images) beside it.
- **For the translators:** write messages as plain sentences: no `[n]` needed, the build wraps at 232 px and pages
  itself. Drop `[rb:…]`. Keep `[choice:…]`, `[w]`, `[p]`, `[name:N]` (0 surname, 1 given name). Widths per group are in
  `docs/boxes.tsv`; byte limits in the `max` column (track titles 19, side-story titles 31, logic topics 45, database
  titles 69). `arm9:6e6f4` must start with `[n]`: the player's names come before it.
- **For later phases:** the warp patches arm9 addresses (`docs/re/debug.md`); don't move that code. Save-editor unlock
  flags (chapters, sound room, database) are not mapped; `NODES=1` in `warp.lua` unlocks them in RAM instead. The
  underline cursor of the name entry is as wide as a kanji (graphics, `name00x`). Database pop-ups cut titles past
  144 px with "…", as in Japanese.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
