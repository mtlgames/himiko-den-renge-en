# Text sites

## EVE event scripts

Encoding, op table, jump offsets and text ops: `docs/re/eve.md` (verified, parser `tools/eve.py`). The earlier
byte-pattern guesses in this file are replaced by it.

Size: 50,171 dialogue ops over three discs, 16,244 unique strings (OMAKE files repeat on every disc); disc 1
EVENT0 is the prologue, disc 2 EVENT1 and disc 3 EVENT2 the two halves of the story.

## Other text sites (`tools/sjscan.py FILE --base HEX`, 2026-12-08)

**verified by sample** plain Shift-JIS (not the EVE single-byte form), printf `%s`/`%d` inside:
| File | Runs (kana, >= 2 chars) | Content | RAM base |
|---|---|---|---|
| `SLPS_018.90` (EXE) | 168 | file errors (debug), memory-card prompts (記録します, メモリーカードが在りません), menus | 0x8000F800 + offset |
| `EVENT.BIN` | 255 | strategy advice (次は%s城を攻めましょう), event-side menus | 0x800911B0 + offset |
| `ZMAP.BIN` | 382 | world-map menus and messages (九峪様、会議のお時間です, を編成してください) | 0x800911B0 + offset |
| `TACT.BIN` | 154 | tactics battle: skill/effect descriptions (両部隊を混乱させる) | 0x800911B0 + offset |
| `KAKU.BIN` | 133 | status/army screens, save menu (データセーブ) | 0x800911B0 + offset |
| `OPENING.BIN` 9, `GRED.BIN` 7, `STAFF.BIN` 2, `OPENING/*.DAT` 30 | | not yet sampled | |

Strings there are reached from code by lui/addiu pairs or pointer tables (`tools/recon.py xref ADDR --ovl X.BIN`);
longer English needs relocation into free space found per overlay (open). `TACTDATA/*.LZD` (317 files) are
compressed (header starts `40 10 00 00`); format unread.

**verified noise** (graphics data that happens to decode as SJIS: no readable runs with `--min 4`): `KAKU/*.VLY`,
`PUPPET/*.VLY`, `ZMAP/*.DAT` (TEISATU, MAP0, CLOUD, ETC), `KAKU/*.UPL/UMP/TRS/TRD`. Text drawn inside those images
belongs to the graphics survey.
