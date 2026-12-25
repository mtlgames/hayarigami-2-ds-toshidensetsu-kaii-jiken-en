# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 setup passed 2026-12-26). Last build: none yet.
- **Done:** dump hashed (`rom.sha1`), DeSmuME qa-6 fetched, hooks and `tools/check.py` wired, guard hook blocks the canary in session. `emu.py --selfcheck --frames 1300 --mash-key down` passes on the original: boot, input, Lua. `tools/routes/boot.txt` goes cold boot -> title -> new-game menu (prologue / scenario select).
- **Next:** phase 1: earlier patches and docs, filesystem, compression, text encoding, pointers, control codes, graphics-text survey into `docs/re/`. Title, menu and prologue buttons are drawn as graphics (seen on the boot route).
- **Open bugs:** none.
- **Waiting on the user:** non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`) is untested. The window opens and runs the game, but Windows refused it focus in the unattended session, so no key could be sent. Headless input works.
