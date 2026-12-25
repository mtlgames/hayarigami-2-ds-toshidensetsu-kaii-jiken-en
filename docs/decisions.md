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
| D9 | 2026-12-26 | Publishing | - | Push commits to `main`; never create a GitHub release or change the repo's visibility. The run ends at a built, verified release zip. |
