# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/OldStandard-Bold.ttf | github.com/google/fonts, ofl/oldstandardtt | OFL 1.1 (fonts/OldStandard-OFL.txt) | yes, as pixels | the 200 database headers (`tools/gfx_terms.py`) | none |
| fonts/CaveatBrush.ttf | github.com/google/fonts, ofl/caveatbrush | OFL 1.1 (fonts/CaveatBrush-OFL.txt) | yes, as pixels | splattered brush lettering (title menu, Save/Load) | none |
| fonts/narrow.txt | drawn for this project | same as the repo | yes | name plates and the tightest labels | - |
| fonts/latin.txt | drawn for this project | same as the repo | yes | all English text: replaces the Latin glyphs of `g2d/font_00.NFTR` and `font_01.NFTR` | - |
