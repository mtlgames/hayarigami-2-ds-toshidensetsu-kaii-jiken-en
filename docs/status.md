# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1 recon passed 2026-12-26). Last build: none yet.
- **Done:** dump hashed, DeSmuME qa-6 fetched, hooks and `tools/check.py` wired, `tools/routes/boot.txt` goes cold
  boot -> title -> new-game menu. Phase 1: `docs/re/` (script encoding and bytecode, other text, fonts, ROM space,
  graphics survey); `tools/unpack.py`, `tools/scriptdat.py`, `tools/ndsgfx.py`, `tools/recon_check.py`.
- **Next:** phase 2: find how scenes are selected (label ids in `dat/*.dat`, `story.did`, the `.tre` flow charts,
  the save format) and build the warp. Start from the arm9 loader of `episodeN.dat`
  (`ndspy.codeCompression` decompresses arm9; `python -X utf8 tools/unpack.py` dumps everything to `work/unpack/`).
  Size of the job for later phases: about 1.1 M Japanese characters in the scenario, plus about 100k in
  `OccultFile.dat` and `Logic.dat`, and about 500 images with text.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
