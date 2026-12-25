# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started (phase 4 extract passed 2026-12-26). Last build:
  `build/hayarigami2_en.nds`, identical to the dump (no edits yet).
- **Done:** phase 0 setup, phase 1 recon (`docs/re/`), phase 2 debug tool (`docs/re/debug.md`):
  `tools/debug/regen.py` reaches all 129 scenes of `scenes.tsv` from a cold boot, loads 5 edited saves and runs the
  string viewer (about 15 min; needs a free emulator slot or two). Phase 3: `tools/build.py` (`Image`: unpack, edit
  `files` / `arm9`, `pack()`), exact LZ10 compressor `tools/lz10.py`; a fully recompressed ROM passes the boot smoke.
  Phase 4: `tools/extract.py` -> `script/*.tsv` (32,248 strings, 1.23 M characters; id, box, jp, en, max), parsers
  and writers in `tools/textfmt.py` (every source rebuilds from its strings, label and offset tables included).
- **Next:** phase 5. Build step that applies `script/` through `textfmt` (`Source.build({id: text})` into
  `build.Image.files` / `arm9`); marker build; font and VWF decision (`font_00` has no A-Z, `docs/re/text-sources.md`);
  whether a message takes extra `[w]` / `[p]` pages; a width measurement and shot per box group (`box` column) in
  `docs/boxes.tsv`; arm9 relocation for strings that outgrow their slot; English name entry; byte limits of the
  fixed fields (chapter titles 31/15, sound-room titles 19/31, logic topics 45, encyclopedia titles 69). Also for
  phase 6: about 500 images with text.
- **For later phases:** the warp patches arm9 addresses (`docs/re/debug.md`); a build that moves arm9 code must
  update them. The viewer takes JP script offsets (the ids in `script/`); once inserts move text, `view.py` must map
  them to the built scripts. Save-editor unlock flags (chapters, sound room, database) are not mapped; phase 8
  stress saves will need them. `tools/batches.py` (skill asset) needs its ADAPTER fitted to the codes in
  `docs/re/script.md`; `[rb:…]` is dropped in English.
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`)
  is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key
  could be sent. Headless input works.
