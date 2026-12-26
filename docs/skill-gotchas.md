# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `emulator-qa.md` §DeSmuME: `emu.py --selfcheck` at the default frame 900 fails on Hayarigami 2 DS (title shown but input still ignored; Start never does anything). `--frames 1300 --mash-key down` passes.
- `emulator-qa.md` §DeSmuME: emulators run at idle priority, so on a machine at 100% CPU a 3,000-frame run made no progress and hit the default 300 s timeout (exit 124); pass a large `--timeout` and run it in the background.
- `emulator-qa.md` §DeSmuME: under the headless fork's JIT, `memory.registerexec` hooks never fired here (QA-FORK.md says they do); with `--debugger` they fire. RAM and code pokes work under the JIT.
- `emulator-qa.md` §Debug tool: the JIT crashes (0xC0000005) on some screens, and `scene_states.py` can't pass `--debugger` to `emu.py`; `tools/debug/regen.py` wraps `emu_run` to retry a crash under the interpreter.
- `platform-nds.md`: `ndspy.lz10.compress` matched none of this dump's blobs; greedy longest match taking the farthest one (distance 2+, no end padding) matched all 1,077 (`tools/lz10.py`). `ndspy.codeCompression.compress` differs from the dump's arm9 in one footer byte and boots.
- `setup.md` §Emulators: the GUI keyboard check can't run unattended: `SetForegroundWindow` is refused for a background process, so DeSmuME never gets the key.
- `emulator-qa.md` §Debug tool: `--route-str` input runs at fixed frames, before a warp script's own queued presses end; give the warp script its own "input after arrival" variable instead.
- `emulator-qa.md` §Visual QA: `sheet.py --changed 0.02` drops frames that differ only by a small pop-up or cursor; list the frames by hand when a menu "does nothing".
- `pipeline.md` §Marker: fill each string to its box's exact pixel budget with a visible `|` at the end (`tools/debug/measure.py`): one shot proves a width, where id markers only prove the group.
- `platform-nds.md` §Text: look for `strlen` followed by a multiply (6, 12, 13): the game centres or sizes by bytes, which is wrong once text is proportional. Also for fixed-length copies of a string whose pointer you relocate.
- `translation.md` §Review: reviewers' corrections come back as TAB lines in the report; read them from the subagent's `.jsonl` transcript (`tools/review_fixes.py`), since the task `.output` file can be empty. Keep leading spaces, and expect a mistyped id now and then.
- `graphics.md` §Parallel redraws: several cells can share tiles. After writing, render every cell again and fail if a cell without a new picture changed (`tools/gfx.py redraw`).
- `pipeline.md` §Width gate: `boxes.py` reads both tables without a header row (a header counts as a group); comment it with `#` in BOXES.tsv.
- `setup.md` §Harness: a harness can start a check with an invalid stdin handle; on Windows every `subprocess` call that redirects only some streams then dies with `WinError 6` (`emu.py` does this too: its `Popen` sets stdout and stderr only). Gate scripts here pass `stdin=subprocess.DEVNULL`, which their children inherit; `tools/debug/regen.py` does not yet.
- `emulator-qa.md` §Tours: a tour that exits 0 can still miss most of its screens: a database route went round the first 40 of 200 entries, a credits run stopped at 60%, and two of seven boards never opened. Check what the shots hold (count distinct pictures, test for the screen's own colours), not that they exist.
- `emulator-qa.md` §Tours: never cross a scrolling view with timed key holds; its speed changes with what is on screen. Find the scroll position with a RAM dump per shot and `ramsearch.py`, then write it (`tour.py` `VIEW_AT`).
- `emulator-qa.md` §Visual QA: compare each page's picture with its text glyph by glyph (`tools/debug/textqa.py`, 31,500 pages) and keep the reviewer for menus and art; the reviewer alone would need thousands of sheets.
- `graphics.md` §Edit and re-import: a picture made of several sprites may be drawn scaled about its origin, the sprites moved but not shrunk (98% here): pixel columns at the seams disappear. Compare a lettered picture with its shot pixel for pixel before drawing a whole set.
- `emulator-qa.md` §Hooks: `ThreadPoolExecutor` hides a worker's exception until its result is read, so a long run goes on without it; read results as they complete and stop at the first exception.
- `emulator-qa.md` §DeSmuME: a full `L.dump_ram` and a `L.shot` in one frame run over the Lua instruction limit and end the run with "Lua frame advance functions are not yet implemented"; dump a frame earlier.
- `translation.md` §Review: a mistyped id in a fix line passes every check and overwrites a neighbour's line. Before the polish pass, compare each entry with the translator's first output and its neighbours'; file the Minors with `qa_gate.py verdict --polish` as each review returns (batch-review Minors were left in transcripts).
- emulator-qa.md §Visual QA: a paired sheet (EN|JP side by side) is shrunk to the width the model reads; use one column of 2x pixels per ROM, or small text is misread.
- graphics.md §Survey: read the art brightened and at full size, not as thumbnails: dark pictures hid seven legible signs, second cells and animations two more.
- graphics.md §Edit and re-import: pictures drawn from script text (titles, terms) go stale when the text changes; give the generator a --check and run it in the gate.
- emulator-qa.md §Visual QA: `qa_gate.py init --glob "*.png"` over a tour dir also takes the raw frames in its subfolders (2,457 here): add `--exclude "_run/*"`.
- emulator-qa.md §Visual QA: "unreadable at sheet scale" is no defect, and another pass at the same size won't clear it: cut the sheet in halves at 2x (`tools/debug/closeup.py`). The first real look at 12 such sheets found two defects.
- emulator-qa.md §Debug tool: setting every story flag to open all lists can also block a flow (a flag may mean "slot is empty"); clear those flags in the warp.
- pipeline.md §Release: `jp_left.py` on an NDS ROM with LZ10 files and a packed arm9 scans noise; unpack and scan the text files, and count an arm9 run only when a pointer reaches it (`tools/jp_gate.py`).
- pipeline.md §Release: `release.py` refuses existing release files, so the phase-9 check in status.json needs `--force` to be re-runnable.
- pipeline.md §Release: `release.py` runs `batches.py chapters`, which fails on any list table left out of the story; add it to the menus set.
