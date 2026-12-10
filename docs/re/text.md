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

`TACTDATA/*.LZD` are LZSS-compressed images and map data (`graphics.md`), except **TCCMN** (session 22, verified):
decompressed (61,236 bytes, loaded at 0x800C0468, the same file on all discs) it ends in text. From +0xE60A, 37 方術
ability records (name padded to even, then 20 bytes of fields; TACT builds the RAM table 0x800D9764, 24-byte
records with a name pointer) and from +0xEAAC the battle-map records (u16 offset table, then name + 12 bytes of
fields each; 無し, 練習面, 隠れ里１ .. 暗黒神殿; the current battle's name is copied to 0x800BEAB0 for the top-left
plate). All kanji: the kana-requiring run scan missed them (checked: every other binary's kanji-only runs are noise).
Extracted as `script/bin/TCCMN.json` (82 strings, ids = RAM address), written back re-encoded by `tools/lzd.py`.
**Layout (session 35, verified in game):** header u32 1, u32 0x0C, u32 5, then 5 (offset, size) pairs; sections 3
(abilities, +0xE5BC) and 4 (maps, +0xEAAC) each start u16 byte size, u16 count, u16 record offsets in halfwords.
TACT's CMNDATA init (0x800A36BC) unpacks the file into a scratch buffer (`[0x800BCFBC] - 0x20000 - size`), turns the
section offsets into pointers (0x80093860) and copies each section into the heap (malloc 0x80095eac, memcpy
0x8002fe94): 0x800CEA24 is that heap copy, not a fixed load address, so the file may grow.
`insert.tccmn_rebuild` rewrites both sections with the English names (+90 bytes); the 方術 list and the map plate
show them on the build. Map names go to a 16-byte buffer at 0x800BEAB0 (next variable 0x800BEAC0): at most 15
bytes (`tests/test_insert.py`). The
other LZD files hold no text (all decompressed and scanned). `GRED.BIN` is a
developer graphics editor (ランダム作成, セーブ, ロード, スケール; no code references found, likely unused). The
OPENING.BIN/STAFF.BIN runs are noise.

## Pointer forms (`tools/strrefs.py`, **verified** by xref over EXE + overlay, 2026-12-08)

String start (back to the previous NUL) -> how code reaches it:
| File | pointer word (tables) | lui/addiu pair | none found |
|---|---|---|---|
| EXE | 149 | 8 | 11 |
| EVENT.BIN | 144 | 19 | 13 |
| ZMAP.BIN | 260 | 56 | 29 |
| TACT.BIN | 15 (+2 both) | 106 | 11 |
| KAKU.BIN | 91 | 22 | 13 |

Almost every "none" is image/code bytes that decode as SJIS. Real strings with no direct reference are few and
start at odd addresses (EVENT ＳＴＡＲＴで終了 0x80092FCD, ZMAP を編成してください 0x80091515 and
まだまだ経験不足のようだな、0x8009175D): probably the tail of a string reached by base+offset; check each one at
extraction. So the overlay inserter must rewrite pointer words and lui/addiu pairs (both halves; the low half can sit
up to 16 instructions after the lui, `strrefs.py` uses the recon.py rules). `work/strrefs.tsv` lists every string.

## Extraction (phase 4, `tools/extract.py`, **verified** by roundtrip + coverage, `tests/test_extract.py`, 2026-12-09)

- EVE: every op of every script parses back to back from 0 to the file end; text sites are 85 (T), 87 (choice
  list), C0 (3 choices), F5 (printf, OMAKE horse race); every other string argument is plain ASCII (file names).
  37,827 dialogue + 500 choice + 30 printf entries in 145 unique files. 519 entries mix table bytes with Shift-JIS
  pairs for the same kana (kept exact by `wide`). Controls in the corpus: 0D, 15, 12 (19x), 09 (5x), and `13 xx`
  for `C D I S` (DISC) and half-width `｢ ｣ ｯ`.
- Binaries: 1,796 strings (EXE 438, EVENT 226, ZMAP 521, TACT 186, KAKU 418, GRED 7 unused). Text controls there:
  0x0D new line, 0x10-0x13 pad-button icons (`{12}はい {13}いいえ`: a filter without 0x13 dropped every yes/no
  prompt), 0x15 end of box, 0x0A only in debug printf. Name tables live in the EXE: castles 0x800106B8.., units
  0x80011244.., items 0x80011644.., spells 0x80011AA4.., characters and classes 0x80060124.. (8-byte slots), spell
  short names 0x80060618..; ZMAP 0x800923A0.. has names with katakana readings (イガ 伊雅).
- **Packed pools**: EVENT 0x80091FE4 and ZMAP 0x80093B68 are one kanji + NUL per heroine (伊 志 星 藤 香 ...), only
  the first referenced: index * 3 from the base. The extractor follows every string to the next one after its NUL
  padding.
- **Data that decodes as text** (`script/bin/noise.tsv`, never translate): the EVE kana tables (EXE 0x8002D644 and
  copy 0x8002E61C), a KAKU glyph list at 0x8009136C (18 kanji + pad icons: the KAKU screens' preloaded glyphs; an
  English font plan must check what reads it), Shift-JIS code tables at EXE 0x80052D74 and 0x800580E0, and code
  bytes.

## EVE size limits (**verified** from the loaders, 2026-12-08)

- EVENT.BIN loads `\EVENT%d\%s` into a `malloc(0x10000)` buffer (EVENT.BIN 0x80093640 -> 0x800936F0); ZMAP.BIN loads
  B_/C_/FIE_C_/TANSAKU/ZMAP1 into `malloc(0x18000)` (ZMAP.BIN 0x80094864, pointer 0x800D190C).
- Jump targets are 16-bit offsets from file start, so 65,535 bytes is a hard ceiling whatever the buffer.
- Largest files: `EVENT1/N0.EVE` 58,160 bytes (32,853 of them text), `EVENT2/N0.EVE` 53,551, then FIE_C_06 ~33 KB.
  Text is 37% of all EVE bytes. English roughly doubles the text bytes, so N0 cannot keep its text inline:
  **phase 5 needs text moved out of the EVE files** (e.g. text op -> id into a per-file English bank loaded on the
  heap, which has 1.1 MB: below) or 32-bit jumps. Decide at the engine spike.

## Free space and RAM (2026-12-08)

- Overlays all load at 0x800911B0; each file ends in its own BSS (zero-filled in the file and **in use**: EVENT.BIN's
  globals 0x800BAE84.. are there), so the zero runs inside overlay files are not free space.
- Heap (K&R malloc 0x8002EEC4, init 0x8002EE64(base, size), free list at 0x800568A0), set per overlay:
  EVENT 0x800DD000 + 0x11B000, ZMAP 0x800E0000 + 0x118000, KAKU computed from a table (ends at 0x801F8000),
  EXE boot 0x8015A000 + 0x96000; STAFF (0x80091208) and OPENING (0x8009133C, 0x80094314) init their own (bounds
  not read yet). TACT.BIN has no heap-init call (inherits ZMAP's? unverified).
- **Candidates** (guess: unreferenced gap between overlay end and heap start; trap-fill and tour before use):
  EVENT.BIN 0x800D99D0-0x800DD000 (13,872 bytes), ZMAP.BIN 0x800D4FC8-0x800E0000 (45,112 bytes).
- EXE zero runs >= 256 bytes total 10 KB (largest 0x80056925, 4,203 bytes); unverified, probably BSS too.

**verified noise** (graphics data that happens to decode as SJIS: no readable runs with `--min 4`): `KAKU/*.VLY`,
`PUPPET/*.VLY`, `ZMAP/*.DAT` (TEISATU, MAP0, CLOUD, ETC), `KAKU/*.UPL/UMP/TRS/TRD`. Text drawn inside those images
belongs to the graphics survey.
