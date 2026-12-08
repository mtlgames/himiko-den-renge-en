# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

All of D1-D8 came from the owner's standing answers injected into the one-shot run (Orca dispatch, 2026-12-08).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-08 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-08 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-08 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-08 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default; full names and terms, abbreviate only as a flagged last resort). |
| D5 | 2026-12-08 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-08 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint without asking. |
| D7 | 2026-12-08 | Existing saves / memory cards | user supplies, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-08 | Review agent when no subagents | claude/codex/opencode | `claude:claude-opus-5-5:high` (the agent running setup). Orca refuses nested workers: independent reviews run as a fresh read-only pass by this agent or `codex exec` if available. |
| D9 | 2026-12-08 | Git identity | ask, preset | Already set by new-game.ps1; do not change. |
