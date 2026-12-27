# Hayarigami 2 DS: Toshidensetsu Kaii Jiken (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/hayarigami2_en.nds (checks the dump against `rom.sha1` first; `--recompress` rebuilds every packed blob)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Boxes:    `python -X utf8 tools/boxes_check.py`  (width gate over `docs/boxes.tsv`, marker ROM boot; shots from `tools/debug/measure.py`)
- Marker:   `python -X utf8 tools/marker.py`  -> build/marker.nds, every string replaced by its id and filler
- Extract:  `python -X utf8 tools/extract.py`  -> `script/*.tsv` from the dump; keeps the `en` column
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayarigami2_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayarigami2_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 2800 --sheet` (scenes: `tools/debug/scenes.tsv`; add `--debugger` if the emulator crashes; never ask the user to play to a scene)
- All scenes: `python -X utf8 tools/debug/regen.py [--rom build/hayarigami2_en.nds]` (states + proof shots in `work/states/`); string viewer `tools/debug/view.py <file>:<hex>`; save editor `tools/debug/save.py` (`docs/re/debug.md`)
- QA gate:  `python -X utf8 tools/qa_check.py` (phase 8: smoke, visual verdicts, text coverage, centred boxes; about a minute, reads what the next line's tools made)
- QA runs:  after a text change `tools/debug/textqa.py` (every message page against its text; only what changed) and `tools/debug/menuqa.py [kind]`; after any change `tools/debug/tour.py [NAME ..]`, then `--log`, then the skill's `qa_gate.py init/todo` and `vqa.py` (`docs/visual-qa-brief.md`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify, written in phase 9; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Setup check: `python -X utf8 tools/doctor_check.py`

## Paths
- Original ROM: `rom/hayarigami2.nds` (game code C42J; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (release `qa-6`, URL in its `SOURCE.txt`; `"$(python tools/skill.py)/scripts/fetch_emu.py" desmume --version qa-6`; gitignored; default settings). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The title screen ignores Start and ignores input at frame 900; press Down or A from about frame 1300.
- NDS: ndspy `save()` is not byte-exact; save through the skill's `ndsrom.py`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
