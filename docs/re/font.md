# Font (HMKKNJ.DAT)

- **verified** (EXE 0x80012D14): the boot code allocates 0x4B000 bytes, loads `\HMKKNJ.DAT` (64 KiB) with the file
  loader 0x800189C8, then calls 0x8001C984(buf, 0x380, 0x100, 0x3C0, 0x100): an upload to VRAM at x=896, y=256
  (128 halfwords x 256 rows = one 4-bpp 512x256 texture page area).
- **verified** (session 74, `tools/font.py`): the upload is **two 256 x 256 4-bpp pages**, not one 512-wide image:
  bytes 0..0x7FFF go to VRAM x 0x380 (128 bytes a row), 0x8000.. to x 0x3C0. Rendering the file 512 px wide (the
  first guess) gives garbled glyphs.
- **verified**: each page holds **four 1-bpp glyph planes packed into one 4-bpp texture**; each bit plane is a
  separate glyph sheet, picked at draw time by a CLUT that lights one bit (CLUT x + plane*16). Consecutive
  characters rotate through the planes.
- **verified** (glyph lookup EXE 0x8001C5C4, drawer 0x8001CA44): half-width ASCII 0x20-0x7F is row 0 of page 1,
  index i = code - 0x20, u = (i>>2)*6, v = 0, plane i&3, 6 wide; half-width katakana follow (u 144..239); the
  full-width rows start at v 11, 12 wide. Every row is **11 px**, packed with no gap, and the drawer draws every
  sprite 11 rows tall (`addiu v0,zero,0xB` at 0x8001CB90). ASCII: caps rows 0-10, lowercase x-height rows 4-10,
  baseline row 10. Lines are 14 px apart, so 3 px of each line is free below the glyphs.
- Descenders (D33): g j p q y are redrawn 2 rows higher with tails in rows 9-10 and drawn 2 px lower
  (`tools/font.py`, `tools/asm/text.asm` glyph_drop / glyph_y). A taller sprite for every glyph would show the
  next sheet row (no free 13-row space in any plane).
- The renderer already draws single-byte ASCII: event text uses `21 !`, `3F ?`, `28 (`, `29 )`, `20` space, and
  `13 44 13 49 13 53 13 43` = "DISC" (`docs/re/eve.md`). So an English script can use the existing half-width Latin
  glyphs; widths (fixed 6 px vs. a VWF) and lowercase quality are phase-5 decisions.
- Still open: the SJIS -> glyph-index function (find the caller of the CLUT/plane select in the draw routine, or
  break on reads of the text buffer 0x8002D4A4 from the box drawer), exact cell sizes, and whether the 4th plane is
  full.

Render it again: per 32 KiB page, unpack each byte to two nibbles (low first), 256 px per row, and take bit k of each
nibble for plane k (`tools/font.py read` does one ASCII cell; `python -X utf8 tools/font.py show`).
