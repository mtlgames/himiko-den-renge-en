# English text engine (phase 5)

## Event text out of the EVE files (**verified** in-game, 2026-12-09)

- `tools/asm/text.asm` (armips, applied by `build.py` to each disc's EXE and EVENT.BIN) replaces both interpreters'
  text readers (0x8002D3D0, state 0x8002D48C, buffer 0x8002D4A4; copy 2 at +0xFD8 for ZMAP.BIN). Every op-85 text
  argument is now `1F lo hi 00`: a NUL-terminated string at file offset (hi*256+lo)*2 in a bank appended to the
  same EVE file. The reader copies it as is into the 256-byte line buffer. Only callers: EVENT 0x800A2970, ZMAP
  0x800B747C (op-85 handlers, C calls: t0-t9 free).
- `tools/insert.py` rebuilds each EVE: bytecode with refs (jumps re-based), then the bank (deduplicated; offsets
  even, both ref bytes non-zero so the argument is still a plain C string for every parser). Untranslated lines
  go in expanded exactly as the original reader wrote them (`expand()`), so a normal build shows Japanese.
- EVENT.BIN's script buffer malloc(0x10000) -> 0x20000 (`lui a0,2` at 0x80093644). ZMAP's stays 0x18000.
  insert.py refuses a file over its buffer and a line over 255 bytes. Sizes (stats): marker build N0 108,902
  (limit 131,072), FIE_C_06 70,465 (limit 98,304).
- Op 87/C0 choices and F5 printf are still inline Japanese (they use the raw-string reader 0x8002D3A4 and decode in
  their handlers: not traced yet).
- Probe: `tools/lua/probe_text.lua` (warp.py `--debugger --probe`) logs each line's ref and bank string.

## Disc layout: grown files

`build.stage` moves a file that outgrows its sectors to the end of the data track (before the closing 150-sector
dummy) and leaves a `<dummy>` at the old LBA. Without that dummy mkpsxiso writes all-zero raw sectors there, and the
game's boot directory scan (EXE 0x800174xx: reads 32 sectors from each directory's LBA into a file cache at
0x80065540, 32-byte entries) hung on 読み込み中 when the hole sat right after the EVENT0 directory. Disc 1's data
track grows; its CD-DA track files keep their size (the cue is per-track files) and the title/opening ran fine.

## Renderer: single-byte characters (**partly verified**, open)

- Op 85 sets window 2's text pointer (0x800D6328 = 0x800D6308 + 2*12 + 8). EVENT 0x800A73C8 lays text out one
  character per call into a 40-column x 3-row byte grid at 0x800D5810 (rows +0x28, +0x50): bytes < 0x80 take one
  cell, x += 6 px; Shift-JIS x += 12; it wraps by itself when x + 6 passes the window width (window +6) and moves
  14 px down on 0x0D; 0x15 = end of box (0x0C also handled). So a line has 40 half-width cells at most (the box
  shows fewer: measure).
- The grid rows are drawn by EVENT 0x800A95FC -> EXE 0x8001CA44.. (string drawer). **Bug to fix next:** ASCII
  letters do not draw as Latin: `ABC abc 123` showed `モ` as its first cell (work/qa/warp/a00s, f9830). Find how the
  drawer maps a single byte to a glyph (half-width katakana / the font sheet HMKKNJ.DAT, `font.md`), then either
  remap it to the half-width Latin glyphs or add a VWF Latin font.
- In the prologue the mash route skips lines with no voice in ~50 frames (voiced lines wait for the voice); take
  shots every 10 frames (`warp.py --shot-every 10`) to catch a line.
