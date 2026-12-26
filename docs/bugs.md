# Bugs

Agent playtests of every chapter on the release candidate (build 4f780ab5, 2026-12-26): no freeze, no blocker, no
Japanese left in dialogue. Sessions under `work/playtest/`. Each line is fixed or ruled. The released build differs
from the played one by these fixes and by the story re-check's wording (`docs/polish.md`); it was re-checked by
`textqa.py`, `menuqa.py` and the tour, not played again.

## Fixed

- [x] ep0:96c8 - a short forced line, "Something / like this" (fixed)
- [x] ep0:e4a8 - six dots in the art gallery line (D17) (fixed)
- [x] ep0:dc8c, ep0:11058 - "She knows" answers "Did she know" (fixed)
- [x] ep1:10da8 - "Not that she-- that Mai-san" reads as a broken sentence (fixed)
- [x] ep3:1a06c - "cut in in" (fixed)
- [x] kagome:7b38 - "people cushions" (fixed)
- [x] kogure:4424 - "Which way should I go?" asks about transport (fixed)
- [x] kogure:5cf4 - "The man in charge" refers to nothing (fixed)
- [x] kogure:7eec - "Inui Station" beside the train station (fixed)
- [x] new:2da8 - "call it a day" for giving up (fixed)
- [x] new:6cd4 - "lost to fear" (fixed)
- [x] yuuka:4b44, 608c, 6a58, 6e50, 73c0, 9bc4, b1c4, bb24, cec4 - stilted or literal lines (fixed)
- [x] Sound Archive hint "X Button Check" reads like a test of the button (fixed: "X Button: Check")
- [x] Sound Archive track 入境 "Entering" is vague (fixed: "The Threshold")

## Ruled, not changed

- [x] Gaps around green keywords, before punctuation and at a line start (waived: the red-green brackets fill a whole cell
  as in the Japanese; docs/visual-qa-brief.md)
- [x] The page arrow alone on a line (waived: the Japanese line ends with its own break before the page end)
- [x] A page or line ending mid-sentence (waived: the sentence is longer than a page holds; the wrap turns after a
  sentence wherever one fits)
- [x] The save slot preview stops mid-word (waived: the game stores a fixed number of letters, as the Japanese does)
- [x] ep0:60f8 "Kazami...-kun?" (waived: the Japanese hesitates before くん)
- [x] yuuka "a mail" (waived: D14 rules "mail" for メール)
- [x] ep2 "Chief" for the theater company's 代表 (waived: the chapter, its files and the database call Ando that)
- [x] Map sign "Destinyla..." (waived: the original sign is cut off the same way)
- [x] The hospital's faint embossed name (waived: it cannot be read in the original, D16)
- [x] Text over the theater poster and over the stalker's letter (waived: the game's own layout)
