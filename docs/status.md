# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started (phase 3 identity build passed 2026-12-26). Last build:
  `build/hayarigami2_en.nds`, identical to the dump (no edits yet).
- **Done:** phase 0 setup, phase 1 recon (`docs/re/`), phase 2 debug tool (`docs/re/debug.md`):
  `tools/debug/regen.py` reaches all 129 scenes of `scenes.tsv` from a cold boot, loads 5 edited saves and runs the
  string viewer (about 15 min; needs a free emulator slot or two). Phase 3: `tools/build.py` (`Image`: unpack, edit
  `files` / `arm9`, `pack()`), exact LZ10 compressor `tools/lz10.py`; a fully recompressed ROM passes the boot smoke.
- **Next:** phase 4 (extract) into `script/`: the scenario bytecode (117 opcodes, the label table that every length
  change must rewrite, whether `*.tre` / `story.did` hold offsets), then `Logic.dat`, `OccultFile.dat`,
  `Selecter.dat`, `keyword.dat` and arm9 strings (`docs/re/text-sources.md`; arm9 cannot simply grow, see "Writing
  it back"). Size of the job: about 1.1 M Japanese characters in the scenario, about 100k in `OccultFile.dat` and
  `Logic.dat`, about 500 images with text.
- **For later phases:** the warp patches arm9 addresses (`docs/re/debug.md`); a build that moves arm9 code must
  update them. The viewer takes JP script offsets; once inserts move text, `view.py` must read the built scripts.
  Save-editor unlock flags (chapters, sound room, database) are not mapped; phase 8 stress saves will need them.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
