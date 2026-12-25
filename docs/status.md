# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started (phase 2 debug tool passed 2026-12-26). Last build: none yet.
- **Done:** phase 0 setup, phase 1 recon (`docs/re/`), phase 2 debug tool (`docs/re/debug.md`):
  `tools/debug/regen.py` reaches all 129 scenes of `scenes.tsv` from a cold boot, loads 5 edited saves and runs the
  string viewer (about 15 min; needs a free emulator slot or two).
- **Next:** phase 3: `tools/build.py` that unpacks and repacks with no edits, byte-identical to the dump (copy the
  skill's `ndsrom.py` into `tools/`; ndspy `save()` is not exact), as a test in `tests/`.
  Then phase 4 (extract): 117 opcodes, `dat/*.dat` label table, and whether `*.tre` / `story.did` hold offsets.
  Size of the job: about 1.1 M Japanese characters in the scenario, about 100k in `OccultFile.dat` and `Logic.dat`,
  about 500 images with text.
- **For later phases:** the warp patches arm9 addresses (`docs/re/debug.md`); a build that moves arm9 code must
  update them. The viewer takes JP script offsets; once inserts move text, `view.py` must read the built scripts.
  Save-editor unlock flags (chapters, sound room, database) are not mapped; phase 8 stress saves will need them.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
