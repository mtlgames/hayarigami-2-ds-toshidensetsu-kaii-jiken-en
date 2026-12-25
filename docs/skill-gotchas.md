# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `emulator-qa.md` §DeSmuME: `emu.py --selfcheck` at the default frame 900 fails on Hayarigami 2 DS (title shown but input still ignored; Start never does anything). `--frames 1300 --mash-key down` passes.
- `setup.md` §Emulators: the GUI keyboard check can't run unattended: `SetForegroundWindow` is refused for a background process, so DeSmuME never gets the key.
