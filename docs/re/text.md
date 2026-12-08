# Text encoding and event scripts

## Encoding (EVE scripts) - mixed single-byte kana + Shift-JIS kanji

**verified** by decoding known-looking sentences in `EVENT1/B_02.EVE` and `N0.EVE` (`九峪様のいる本隊に戻りますから`,
`初めまして　私は花火と申します`, `狗根国を倒すために戦われている`), 2026-12-08. Not yet cross-checked against the
draw routine; do that before the table is final.

| Bytes | Meaning |
|---|---|
| 0x81-0x9F, 0xE0-0xEF lead + trail | Shift-JIS double-byte: kanji, some kana (ぜ ぐ ぞ ぁ ...), punctuation （ ） |
| 0x51-0x7D | hiragana in gojūon order without voiced/small kana: 0x51 あ, 0x52 い ... 0x69 の ... 0x7B ろ, 0x7C わ, 0x7D ん |
| 0x40-0x50 | common voiced/small kana and punctuation, partial: 0x41 ？ (guess, ends questions), 0x43 … (guess, always doubled `CC`), 0x45 で, 0x46 を, 0x47 が, 0x49 だ, 0x4E ょ, 0x4F っ; 0x42, 0x44, 0x48, 0x4A-0x4D, 0x50 unknown |
| 0xA1-0xDF | half-width katakana as in Shift-JIS (ｷﾐ, ｵﾚ, ｳｿ), 0xA4 ､ used as the comma, 0xB0 ｰ |
| 0xA0 | full-width space (guess: appears at indents and between sentences) |
| 0x0D | line break inside a box |
| 0x15 0x00 | end of message (followed by the next op) |

English plan implication: the single-byte range 0x40-0x7E is taken by kana, so ASCII cannot be used as-is. Either
remap single bytes to Latin glyphs in the font (the kana go away in English anyway) or use Shift-JIS full-width
Latin (0x8260...), which is 2 bytes per letter and wide. Decide in phase 5 with the font.

## Script format (EVE bytecode)

**guess** (byte patterns, 2026-12-08): each `.EVE` is bytecode with text inline, not a string table.
- A message looks like `8D <3 arg bytes> 85 <text> 15 00` or `9D <n> 00 <..> 85 <text> 15 00`: `8D`/`9D` set speaker,
  portrait or voice; `85` opens the text. Both 0x8D and 0x9D are also Shift-JIS lead bytes, so the extractor must parse
  ops, not scan for text.
- Ops like `29 10 01 00 00 <lo> <hi>` / `2F 10 ...` carry what look like 16-bit in-file offsets (jumps): growing a string
  shifts every later target, so insertion needs a full op parser and offset fix-up (or fixed-length padding).
- Files name other files inline (`歃N1.EVE`, `REN_C_01.EVE`): 0x9F 0x80? prefix then ASCII name, 0x00.
- Rough size: ~27,000 messages (counted `15 00 8D|9D`): disc 1 EVENT0 ~2.2k, disc 2 EVENT1 ~12.2k, disc 3 EVENT2 ~12.0k,
  OMAKE shared.

## Other text sites (Shift-JIS runs with kana, first scan)

`EVENT.BIN` 209 runs, `TACT.BIN` 121, `KAKU.BIN` 93, the EXE 101, `ZMAP.BIN` 220, `ZMAP/*.DAT` ~80,
`KAKU/KS*.VLY` ~1,100, `PUPPET/*.VLY` ~520, `OPENING0.DAT` 13, `GRED.BIN` 4. These may use plain Shift-JIS; check the
kana form per file. `TACTDATA/*.LZD` are compressed: decompress before scanning.

## Font

No BIOS `Krom2RawAdd` (B0:51) calls in the EXE (no `li t1,0x51`). `HMKKNJ.DAT` (64 KiB, same on all discs) is the
likely game font; its format is unread (not 1bpp 16/32-wide rows). Next: dump VRAM during a dialogue box and find
glyph tiles (`tiles.py`, `vramfind.py`), and hook reads of the file's load buffer.

## Open (phase 1 still to do)

- Control-code list with argument counts (op table from the EXE's script interpreter).
- Pointer/offset format inside EVE (which ops hold offsets; check by editing one string length and booting).
- Text box sizes and orientation (dialogue looks horizontal; the attract intro is vertical).
- Free space: files are separate on disc, so growth = rebuild with mkpsxiso; RAM load-buffer limits per EVE.
