# Visual-QA reviewer brief - Hayarigami 2 DS

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything except
your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- The original ROM's sheets (`work/qa/tour_jp/`, same ids) where the tour has a twin, and `glossary.md`.

## How to look
- Read each sheet whole first. Where text is small, zoom in with
  `python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" SHEET.png --crop x,y,w,h --zoom 3 --out work/qa/crops/<your chunk>/crop.png`.
- When something looks wrong, open the same id from `tour_jp/`. If the original shows the same thing, it is the game's
  own behaviour: `ok`, with a note.

## Judge
A tile is a DS screen pair: top screen above, touch screen below (database sheets show the touch screen only).

An `issue` is any of:
- Japanese still visible (kana or kanji) anywhere but in the exceptions below;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters, Japanese pixels left beside English;
- broken line breaks: a word split mid-line, a message page (dialogue) whose last line is one word, a message page
  ending mid-sentence. Database articles are running text that scrolls: a paragraph may end on a short line there;
- an empty box where text belongs;
- a cursor or icon covering a letter; two choices joined on one line; text left over from the screen before;
- English that does not fit the picture it stands on, or cannot be read at the game's size;
- a misspelled word, or a name that differs from `glossary.md`.

A defect that repeats across sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is
never a reason for `ok`.

Standing non-bugs, `ok`:
- text still being typed out, a box mid-fade or mid-scroll, a cursor caught mid-blink; a black screen between scenes;
- anything identical in the original's sheet;
- Japanese kept on purpose: the title logo (はやりがみ / 流行り神2), the company logo 日本一, the kana and kanji keyboard
  tabs of the name entry (あ ア 漢), and blurred lettering in photos of streets and rooms that nobody can read;
- `WWWWWWWW` as the player's name: a test of the widest name;
- the "NO DATA" portraits on the logic board, and the big empty areas between its pictures;
- names cut by the edge of the screen on the logic board: the board is larger than the screen and scrolls. The `board_`
  sheets show it window by window, overlapping, so each name is whole in some tile; their keyword slots are empty;
- "Keyword   Slot   Select Mode" with wide gaps (sprites at fixed places), and `ask_answer`'s headings "Deduction 1";
- a message page that ends mid-sentence when the sentence is longer than the page and goes on on the next one;
- choices and lists aligned to the left, the Music Volume label aligned to the right, `[Off]` where the original has it;
- the `*` that fill the empty letters of the name entry;
- scribbles that stand for print nobody can read in the original either (small print of the theatre poster, pages and
  spines of books, the address on a card, notices on a wall);
- "Detective Kogure" beside "Officer Kogure" or "Sergeant Kogure": the Japanese uses different titles there too;
- where a sheet has two halves, the left one is the English build and the right one the Japanese original. Japanese in
  the right half is never an issue;
- the save slots' preview line, which stops mid-sentence (the game stores a fixed number of letters);
- the red letter in a database heading (the game's own style), and "…" at the end of a long title in a pop-up;
- "Collected 000%" and "Class D" beside a full list: the tour forces the lists open without playing;
- in the picture sheets (`pics_`): a dark band over the lower half of the top screen (an empty message box), pictures
  cut by the screen edge that pan in the game, and the menu buttons of the touch screen.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
