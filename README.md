# Hayarigami 2 DS: Toshidensetsu Kaii Jiken English translation

Unofficial English fan translation of **Hayarigami 2 DS: Toshidensetsu Kaii Jiken** (流行り神2DS 都市伝説怪異事件,
Nintendo DS, Nippon Ichi Software, 2009): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, side stories and interludes | Translated |
| Menus, database, keywords, system messages | Translated |
| Graphics with text (menus, banners, cards, signs) | Translated; the title logo stays Japanese |
| Name entry | Latin letters, up to 8 per name (the kana and kanji pages still work) |
| Credits | Translated |

Known issues: see [Issues](../../issues).

## Base ROM

| | |
|---|---|
| Game code | C42J |
| Size | 67,108,864 bytes |
| CRC32 | 838F4532 |
| MD5 | 370e19fe626fa0eeb98b506b4631747f |
| SHA-1 | 2896349020d776eccaa80519b63f76df82ab63df |

Tested in DeSmuME, from a cold boot. Not tested on real hardware or in melonDS.

A player who enters the surname `Domyoji` and the given name `Akihiko` in the prologue opens a hidden story.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ with `ndspy`, `keystone-engine`, `capstone`, `Pillow`, `numpy`, `opencv-python` and `pytest`, and your
own dump of the Japanese game.

```sh
git clone https://github.com/minhnhattonthat/hayarigami-2-ds-toshidensetsu-kaii-jiken-en
cd hayarigami-2-ds-toshidensetsu-kaii-jiken-en
# copy your dump to: rom/hayarigami2.nds
#   (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/hayarigami2_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Nippon Ichi Software's and is included
only so the translation can be checked against it. Hayarigami is (c) Nippon Ichi Software; this project is not
affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
