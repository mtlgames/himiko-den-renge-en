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
| D11 | 2026-12-09 | Name readings and spellings (phase 6, no owner input: pre-approved defaults) | Hepburn w/o macrons strictly, wapuro (ou), mixed | Hepburn without macrons (D2), except Kouran (香蘭), so it never reads as "Koran". Castle names that pun on real Kyushu places take the real reading (佐瀬帆 Sasebo, 鹿谷 Kanoya); 耶牟原 = Yanbaru (the game's own furigana in A_00). All in `glossary.md`; the owner can change any of them before release. |
| D14 | 2026-12-09 | Readings of 上乃 and 清瑞 (wave-2 reviews b032, b059; no owner input) | on'yomi guesses Ueno/Seizui, the game's kana | The game's own kana: あがの (6 hits, no うえの) = Agano, きよみず (7 hits) = Kiyomizu. Renamed in every translated line and the speaker table (session 29). |
| D12 | 2026-12-09 | How translator agents run in an Orca worker (no subagent types loaded) | in-thread, codex, headless Claude sessions | Headless `claude -p` sessions with the plugin's translator agent definition (`tools/tl_dispatch.py`), several at a time; reviews through `review_agent.py` (D8). |
| D13 | 2026-12-09 | Event boxes that need more room in English | abbreviate, smaller font, extra boxes | Extra boxes: a translator may split a box with `{wait}` (the renderer pages on 0x15); the English is stored word-wrapped at 32 cells, 3 rows a box (`batches.py`). |
| D15 | 2026-12-10 | Name/class fields too narrow for English names (軍団情報 name 7 cells, info class 9; no owner input) | abbreviate names (Kuzrans), engine relayout in phase 7 | Engine work first (D4): names and classes are held to the measured 12-cell name plates (tact_label, kaku_name; `batches.py` WIDENED); the 軍団情報/隊長情報/兵士情報 name and class fields get a phase-7 relayout with a `--qa` shot. `boxes_text.py` keeps the real 7/9 budgets, so phase 7 cannot pass until it is done. |
| D16 | 2026-12-10 | Readings of 嵩虎, 忌瀬, 重然, 閑谷, 魅土, 羽江 and the castles 壱来, 四尾 (EXE review b128; no owner input) | keep the glossary's on'yomi guesses, the game's kana | The game's own kana, as D14: its name-reading list (ZMAP@800923A8..80092520) gives タカトラ Takatora, キノセ Kinose, ジュウゼン Juzen, カンヤ Kanya, ミヅチ Mizuchi, ウエ Ue; the castle kana イチキ Ichiki, シビ Shibi (real Kyushu places, D11). Evidence beyond the list: the きのせ/気のせい pun in B_10, and 亜衣/夷緒/羽江 = Ai/Io/Ue. Renamed in every line, the speaker table and the briefs (session 31). |
| D17 | 2026-12-10 | One Japanese string shown in fields of different widths (EXE review b122/b125; no owner input) | shortest form everywhere, per-field forms | Per-field forms where a field is wider: `batches.py merge --no-copies` gives a wide field (the castle menu) the full "X Castle" while the 10-12 cell map labels keep the bare name. Map labels drop "Castle" (they sit on a castle map); 12-cell short forms are glossary rows (Heaven Ring for Celestial Ring). Fields where even that loses meaning (Biwajima Outer/Inner, the save-slot 城 label, 周目) are phase-7 widenings. |
| D10 | 2026-12-09 | Font for English (phase 5) | the game's own fixed 6 px half-width ASCII (already in HMKKNJ.DAT), VWF, tiny font | Default taken (pre-approved run): the built-in 6 px half-width font. It draws every printable ASCII glyph (0x5C = ¥), needs no font or renderer change, and gives 32 cells x 3 rows per event box, twice the Japanese 16 full-width cells. Revisit with a VWF only if the width gate shows lines that cannot fit. Lowercase g/p/q/y are cramped (descenders): a glyph redraw in HMKKNJ.DAT is a phase-8 polish item. |
