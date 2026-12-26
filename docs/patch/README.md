# Hayarigami 2 DS: Toshidensetsu Kaii Jiken - English translation v{VERSION}

Unofficial English fan translation of 流行り神2DS 都市伝説怪異事件 (Nintendo DS, Nippon Ichi Software, 2009).
This download is a patch. It contains no game: you need your own dump of the Japanese cartridge.

## Your dump

Game code C42J. The patch only works on this exact image:

    {BASE}

After patching you should have:

    {PATCHED}

## How to patch

The patch is an xdelta (VCDIFF) file.

- **Delta Patcher** (Windows) or **MultiPatch** (macOS): choose your dump as the original, the `.xdelta` file as the
  patch, and apply.
- **Command line:**

      xdelta3 -d -s "your-dump.nds" Hayarigami2DS_EN_v{VERSION}.xdelta "Hayarigami 2 DS (English).nds"

## Playing

- Start the patched game from a cold boot. Do not load an emulator savestate made on the Japanese game or on another
  patch version: it carries old text and pictures. In-game saves work.
- The title screen ignores Start: press Down or A once it has finished fading in.
- Tested in DeSmuME. Not tested on real hardware or in melonDS.
- A player who enters the surname `Domyoji` and the given name `Akihiko` in the prologue opens a hidden story.

## What is translated

Story and side stories, menus, the database, keywords and the text drawn in pictures (menus, banners, cards and signs).
The title logo stays Japanese: the game has no official English title art. Name entry types Latin letters, up to 8 per
name; the kana and kanji pages still work.

## Credits

The translation was made with extensive AI assistance (Claude by Anthropic). The fonts Old Standard and Caveat Brush
are used under the SIL Open Font License 1.1. Corrections are welcome on the project's issue page.

Hayarigami is (c) Nippon Ichi Software. This project is not affiliated with them. Do not share patched ROMs.
