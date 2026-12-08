# Font (HMKKNJ.DAT)

- **verified** (EXE 0x80012D14): the boot code allocates 0x4B000 bytes, loads `\HMKKNJ.DAT` (64 KiB) with the file
  loader 0x800189C8, then calls 0x8001C984(buf, 0x380, 0x100, 0x3C0, 0x100): an upload to VRAM at x=896, y=256
  (128 halfwords x 256 rows = one 4-bpp 512x256 texture page area).
- **verified** (render of the file as 4 bpp, 512 wide; scratch script, see below): the file is **four 1-bpp glyph
  planes packed into one 4-bpp texture**; pixel values are mostly 0/1/2/4/8 and each bit plane is a separate glyph
  sheet, picked at draw time by a CLUT that lights one bit. Consecutive characters rotate through the planes (plane
  0 holds ASCII 0x20, 0x24, 0x28 ... `0 4 8 < @ D H L P T X ¥ ` d h l p t x`).
- **guess** (by eye): row 0 is half-width ASCII in 6x12 cells, then half-width katakana, then full-width kana and
  kanji in 12x12 cells. The dialogue box draws 16 full-width characters per line (192 px), so the same width holds
  32 half-width characters.
- The renderer already draws single-byte ASCII: event text uses `21 !`, `3F ?`, `28 (`, `29 )`, `20` space, and
  `13 44 13 49 13 53 13 43` = "DISC" (`docs/re/eve.md`). So an English script can use the existing half-width Latin
  glyphs; widths (fixed 6 px vs. a VWF) and lowercase quality are phase-5 decisions.
- Still open: the SJIS -> glyph-index function (find the caller of the CLUT/plane select in the draw routine, or
  break on reads of the text buffer 0x8002D4A4 from the box drawer), exact cell sizes, and whether the 4th plane is
  full.

Render it again: unpack each byte to two nibbles (low first), 512 px per row, and take bit k of each nibble for plane
k.
