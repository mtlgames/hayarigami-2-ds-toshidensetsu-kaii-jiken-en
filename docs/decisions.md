# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-26 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer. |
| D2 | 2026-12-26 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. Owner's standing answer. |
| D3 | 2026-12-26 | Credits | stay Japanese, translate | English. Owner's standing answer. |
| D4 | 2026-12-26 | Abbreviations | engine work first (default), abbreviate | Skill default (not asked): full names and terms, engine work before shortening. |
| D5 | 2026-12-26 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. Owner's standing answer. |
| D6 | 2026-12-26 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-26 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-26 | Review agent | claude, codex, opencode, antigravity | `antigravity:gemini-4-neon-high` through the skill's `review_agent.py` (harness setting). |
| D10 | 2026-12-26 | Long vowels under D2 (not asked) | strict macron-less, wapuro | Macrons dropped (Soichiro, Domyoji, Otori); exceptions Indou and Yuuka, where the plain form reads as another word or name. Readings follow the game's furigana. |
| D11 | 2026-12-26 | Police ranks (not asked) | official NPA English, familiar ranks | 警部補 is Lieutenant, not "Assistant Inspector": it is said in nearly every scene. The order stays Officer, Sergeant, Lieutenant, Inspector, Superintendent. |
| D12 | 2026-12-26 | Dialect and verbal tics (not asked) | neutral, English devices | Carried by English devices (docs/style-reference.md): Kogure's であります is drill-hall English, Indou's Kansai a lazy drawl. |
| D9 | 2026-12-26 | Publishing (replaced by D18 for v1.0) | - | Push commits to `main`; never create a GitHub release or change the repo's visibility. The run ends at a built, verified release zip. |
| D13 | 2026-12-26 | Title logo under D5 (not asked) | redraw, keep | Kept in Japanese: no official English version of the game exists. Everything else on the title screen is English. |
| D14 | 2026-12-26 | Wording rulings made while translating (not asked) | - | Clock times are 12-hour. Phone メール is "mail". デカおじさん is "Mister Big Cop". Slips in the Japanese stay when they may matter to a case (Iwanaga's entry, 7:53 against 7:58) and are corrected when they are plain errors ("the Smithsonian, in England", `ep0:92ee4`: America). The play's heroine 蘭花 is "Lanhua": "Ranka" hides that she is Chinese. |
| D15 | 2026-12-26 | Layout rulings from the emulator QA (not asked) | - | A database article is running text: its paragraphs may end on one word (a message page may not). The database list names chapters as "Episode 1: Precognitive Dream", the side stories as "Kagome: Zashiki-warashi" (`script/chapter.tsv`), like the save screens. |
| D16 | 2026-12-26 | Signs in the scenery under D5 (not asked) | keep as art, redraw | Every sign a player can read in the art is English (`tools/gfx_signs.py`); marks that cannot be read in the original stay. The bus stop 子倉山 is named nowhere in the script: Kokurayama. |
| D17 | 2026-12-26 | Layout rulings from the visual review (not asked) | - | Result cards keep their text left of the class mark. Lines the original centres are centred on the text area. An ellipsis is always three dots. No paragraph of a message ends on one word alone. Credits: role and names in two straight columns, names centred when alone. |
| D18 | 2026-12-27 | Publish v1.0 | - | The owner said "publish then clean up": repo made public, GitHub release `v1.0`, then `tools/clean.py --yes`. A later release needs a new go-ahead. |
