# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, passed (all phases done). Build `build/hayarigami2_en.nds`, sha1 7b286503.
- **Release:** `release/Hayarigami2DS_EN_v1.0.zip` (xdelta + `docs/patch/README.md`), made by
  `python -X utf8 tools/release.py --version 1.0` (`--force` to remake). Published 2026-12-27 as GitHub
  release `v1.0`, repo public (D18). `tools/clean.py --yes` was run afterwards: before new work, run the skill's
  `fetch_emu.py xdelta3` and `tools/build.py`.
- **Playtests:** eight agents played every chapter on build 4f780ab5; findings and rulings in `docs/bugs.md`. The released
  build differs from it by wording fixes only (plus one Sound Archive hint), re-checked by `textqa.py`, `menuqa.py`, the
  tour and, for the story, a re-review by codex of the lines changed since the story pass (`work/qa/story/delta/`).
- **If the patch is opened up:** DeSmuME only; not tried on hardware or melonDS.
- **What phase 8 checked:** each of the 31,528 message pages against its text on the screen (`tools/debug/textqa.py`; once
  more with the widest names, `--names WWWWWWWW,WWWWWWWW`), 1,657 menu strings (`menuqa.py`), and 180 tour runs whose
  334 sheets have a current verdict (`work/qa/verdicts/`): the independent reviewer's, but for three it flagged against
  the brief, ruled from the script in `ruled_4f780ab5.tsv`. `python -X utf8 tools/qa_check.py` reads all of it.
- **After a change:** `tools/build.py`, then `textqa.py --jobs 7` (only what changed; all pages in 23 minutes when arm9,
  the fonts or the keywords changed), `tour.py --jobs 6`, `tour.py --log`, and for the sheets whose pixels changed the
  skill's `qa_gate.py init` (`--glob "*.png" --exclude "_run/*" --build ..`), `todo` and `vqa.py` with `docs/visual-qa-brief.md` (it lists what is no bug). A sheet with an
  old `issue` whose pixels did not change is not in `todo`: put it in a chunk by hand. One that came back "unreadable at
  sheet scale" (`db_`, `modes_`) goes through `tools/debug/closeup.py`. Seven tour jobs load this machine to 85%: don't
  run `--log` beside them.
- **Rules learnt:** the page turns after a sentence, or at a press of the button, where the text allows it
  (`insert.wrap_message`). Signs in the scenery are drawn in English (`tools/gfx_signs.py`, D17).
  `gfx/shifts_menu.tsv` is kept by hand, `gfx/shifts.tsv` is written by `tools/gfx_credits.py`.
- **Batches:** b001-b004 menus and keywords, b005 prologue, b006-b037 episode 0, b038-b075 episode 1, b076-b107 episode 2,
  b108-b147 episode 3, b148 Domyoji, b149-b163 Kagome, b164-b174 Kogure, b175-b176 Hitomi (new story), b177-b189 Yuuka,
  b190-b194 logic diagrams, b195-b209 database, b210-b213 interludes. Edit `script/*.tsv`, not the batches.
- **For later:** the warp patches arm9 addresses (`docs/re/debug.md`); don't move that code. `ep0:f8d0` is the only
  message with an if-block (`[c:006a..]..[c:006b]`): its two endings are laid out by hand.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
