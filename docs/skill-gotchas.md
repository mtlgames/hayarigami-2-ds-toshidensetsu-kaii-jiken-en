# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `emulator-qa.md` §DeSmuME: `emu.py --selfcheck` at the default frame 900 fails on Hayarigami 2 DS (title shown but input still ignored; Start never does anything). `--frames 1300 --mash-key down` passes.
- `emulator-qa.md` §DeSmuME: emulators run at idle priority, so on a machine at 100% CPU a 3,000-frame run made no progress and hit the default 300 s timeout (exit 124); pass a large `--timeout` and run it in the background.
- `emulator-qa.md` §DeSmuME: under the headless fork's JIT, `memory.registerexec` hooks never fired here (QA-FORK.md says they do); with `--debugger` they fire. RAM and code pokes work under the JIT.
- `emulator-qa.md` §Debug tool: the JIT crashes (0xC0000005) on some screens, and `scene_states.py` can't pass `--debugger` to `emu.py`; `tools/debug/regen.py` wraps `emu_run` to retry a crash under the interpreter.
- `platform-nds.md`: `ndspy.lz10.compress` matched none of this dump's blobs; greedy longest match taking the farthest one (distance 2+, no end padding) matched all 1,077 (`tools/lz10.py`). `ndspy.codeCompression.compress` differs from the dump's arm9 in one footer byte and boots.
- `setup.md` §Emulators: the GUI keyboard check can't run unattended: `SetForegroundWindow` is refused for a background process, so DeSmuME never gets the key.
