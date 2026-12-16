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
- EVENT.BIN's script buffer malloc(0x10000) -> 0x20000 (`lui a0,2` at 0x80093640, the delay slot of the first
  malloc call; pointer 0x800BAE88). ZMAP's stays 0x18000. **Fixed 2026-12-09:** until session 14 the patch sat at
  0x80093644, which sizes the next buffer (0x800BAE8C); N0 (77 KB normal, 109 KB marker) overflowed the 64 KB
  script buffer and every N0 scene (evmode1-7, n0_1, menu_map_turn) froze the emulator right after the load
  (normal build too: not the probe). `tests/test_build.py::test_asm_writes_only_its_ranges` checks the slot.
  insert.py refuses a file over its buffer and a line over 255 bytes. Sizes (stats): marker build N0 108,902
  (limit 131,072), FIE_C_06 70,465 (limit 98,304).
- Op 87/C0 choices and F5 printf stay inline (`insert.INLINE_OPS`, re-encoded in place, jumps re-based as usual).
  **verified** (disasm): the op-87 handler (EVENT 0x8009D824, ZMAP 0x800B2EB4) takes the raw-string reader's
  pointer (0x8002D3A4: the script bytes themselves, no table; choices are plain Shift-JIS on disc) and stores it as
  window 3's text (EVENT 0x800D6334, ZMAP 0x800D27BC); it sizes the box from the longest option in bytes:
  width = ((bytes + 3) / 2 + 3) * 12 px, centred in 320. The table 0x8002D644 is used only by the op-85 reader, so
  ASCII choices draw through the same string drawer. Options are capped at 40 bytes (`OPTION_MAX`). Not yet seen
  in-game: `omake_04_0` (12000 f) and `fie_c_01_1` (13000 f) never reached their choice; `probe_ptr.lua` logs the
  window-3 pointer and its string.
- Probe: `tools/lua/probe_text.lua` (warp.py `--debugger --probe`) logs each line's ref and bank string.

## EXE/overlay strings (script/bin) in place (**verified** in-game, 2026-12-09)

- `insert.bin_patches` writes each string over its original bytes, within `max` (through the NUL padding), on
  each disc's EXE and EVENT/ZMAP/TACT/KAKU.BIN; `build.patches` then runs `text.asm` over the edited EXE. A string
  longer than its room is refused: relocation (free space + rewriting every `refs` entry) is phase 7.
- Marker build: `bin_marker` keeps the byte length (a kanji = 2 ASCII cells), every printf conversion, control
  token and line break; the first run starts with a tag `<X|E|Z|T|K><entry index>.` (X = EXE). In-game the map
  道具 list shows `X155.abc x 1 Z481` with the description `Z297.abcdefghijklm`, the map ring `Z33.abcdef`
  (`work/qa/shots/phase5/`), so the menu drawers take ASCII like the event box.
- The linker shares string tails: `TACT@800911E8` (する) is the last 4 bytes of `TACT@800911D4`. A string inside
  the one before it is skipped by the marker (it shows the tail of its parent's marker); it can't take its own
  English in place. (Session 48: TACT@800911E8 was never a string: its only ref was the EXE overlay table's STAFF
  entry word 0x800529C4 = 0x800911E8; repointing it hung the staff roll. `extract.EXE_NOT_REFS` drops the 8 table
  entry words and the load base 0x800911B0 from the EXE's refs into overlays; the entry is gone.)
- String drawer EXE 0x8001CA44(x, y, colour, a3): a3 is a pointer to a list of string pointers, not a string, and
  the map lists do not go through it. Probe `tools/lua/probe_strings.lua` (read breakpoints over the string
  ranges, LuaJIT: keep addresses positive) logs the first read of each string start per caller `ra`;
  `tools/boxes_text.py groups` turns those logs into `docs/bin_groups.tsv`.
- Glyph lookup EXE 0x8001C5C4(a0 = character code; called by both drawers, 0x8001CB00 and 0x8001CC74): the
  leftover-Japanese probe `tools/lua/probe_glyph.lua` hooks it and logs every Shift-JIS / half-width kana text
  drawn, per caller chain; `tools/glyphscan.py` decodes a tour's logs (marker tour: `warp.py --all --build
  --debugger --probe tools/lua/probe_glyph.lua`). Text drawn as graphics does not pass through it.

## Relocated strings (phase 7, session 34; seen in game session 35: EVENT, ZMAP, TACT, KAKU warps on the build)

- `insert.bin_patches`: a string longer than its room moves (`tools/relocplan.py` dry-runs it, `--tsv` lists the
  new addresses). Room = the whole slot of every moved string + the tail of every shrunk one (coalesced), plus RAM
  past the file end for EVENT (to its heap 0x800DD000), KAKU (to 0x800D99D0, the next heap base in its table EXE
  0x80011BC8; entry 2's heap base, EXE word 0x80011BDC = KAKU's old end, is moved past the growth) and ZMAP (to
  0x800D5900; its first own reference past its end is 0x800D59F0). `strrefs.ref_index` finds no other reference
  into those ranges. The loader takes the longer files (session 35: e_00_0, tact_tut_menu, battle_n_move with
  the 方術 list, battle_e_kaku, menu_map_items warped on the build, all ran through).
- References rewritten: `ptr` words (the word must hold the old address), `exe:` words queued to the EXE (built
  last), lui pairs: the low half always; the lui only when it feeds that one instruction (`_lui_own`: nothing
  between reads rt or branches, except a branch whose delay slot is L; after L, rt is rewritten before any read).
  Otherwise the new address must keep the old high half. An identical string already written (same file, or an
  in-place EXE string: the EXE is always resident) is reused instead of a new copy.
- 4-aligned (the copy routine, e.g. ZMAP 0x800A358C, takes a word path when both ends are aligned); unaligned only
  when no aligned gap is left.
- **Inlined fixed-size copies** (**verified** in game, session 75): that copy is not a strcpy. The compiler inlined
  `char s[] = "..."` initialisers as lwl/lwr/lw/lb copies of exactly sizeof(s) = the Japanese bytes + NUL (unrolled,
  or a 16-byte loop plus a tail) into the message buffer 0x800D1880 or a stack/work array. A longer English string,
  moved or in place, is cut at the Japanese length with **no NUL**. Seen: the turn-end prompt stopped at "Are you s"
  (49 bytes = the Japanese) and Takatora's "time for the council" box closed half-typed (its `{wait}` was past the
  copy; the original holds the box for a button). 18 strings had this from v1.0 on: ZMAP's council call, turn-end
  prompt, trainer/smith/fortune lines, the 天意 stat labels (ZMAP 0x800A5474: label + " has risen"), the 紫香楽 /
  回青 / 蛇渇 battle prompts (0x800A75C8, 0x800A76BC, 0x800A7740), two TACT retreat lines. `insert._inline_copy`
  spots a lui pair whose register is loaded from within 6 instructions; `bin_patches` then refuses English longer
  than the Japanese bytes, and `tests/test_insert.py` replays every such copy on the patched binaries. Wording that
  had to shrink: D34.
- TACT can't grow (its unit table 0x800C6C70 starts at its file end), so it compacts (`COMPACT`: every translated
  string with in-file refs moves); every TACT string places.
- TCCMN (LZSS, no pointers into it) is rebuilt instead: `insert.tccmn_rebuild` (`docs/re/text.md` TCCMN).

## Wider panels (D18, phase 7 session 36; seen in game: `work/qa/shots/phase7/info_army_wide.png`)

- **軍団情報 row panel** (ZMAP 0x800B07D8.., one panel per general, 0x26 px apart): texts first (name x+0x28 from
  army table 0x80053778 + id*0x38 +0; troop slot classes +0x0C/+0x0D -> table 0x80053F58 + id*16 word 0; counts
  are ZMAP strings 0x8009383C/40/50, `－－－－` 0x80093844, `-` 0x80093800), then the panels: 0x800AE82C(x, y, id)
  = left part (portrait frame, name bar), then sprite 0x8009B25C(x+0x4E, y, u 0xB2, v 0, [sp+10] w 0x4C, [sp+14] h
  0x26, [sp+18] 0x140, [sp+24] clut 0x1E9, [sp+34] OT) = right part. Base x = 0x142 - 22*slide (0x800D19EE) +
  per-row offset (0x800D1920, -12 on the selected row). Selection arrow: fixed x 0x7C (ZMAP 0x800AEAB8, cursor mode
  1 at 0x800D19E9).
- `tools/asm/text.asm`: the right part's jal (0x800B0C28) jumps to `army_panel` (EXE 0x8002D430, the spare end of
  the old event reader), which draws columns 0..0x40 at x+0x4E and columns 8..0x4C at x+0x8C (seam inside the bars),
  so the panel is 0x36 px wider; base x and the arrow move 0x2E left; class column x+0x76, count x+0xC4. Name 12
  cells, class 12. MIPS I load delay: an `addu` right after `lh` reads the old register (first try drew piece 2 at
  a garbage x).
- 隊長情報 (ZMAP 0x800AFF78..: name s4+0x2C row 1, class s4+0x2C row 2, level `%2d` (ZMAP 0x80093824) at s4+0x76)
  and 兵士情報 (ZMAP 0x800AED60..: class [sp+0x40] = x+8, HP `%3d` [sp+0x44] = x+0x57, troop icon x+0x6C; three
  row panels u 0 v 0x68 0x80x0x23 tpage 0x180, sprite calls 0x800AF3A0/3EC/44C): the `Lv` and `体` labels are baked
  into the panel textures (ETC.DAT VLZ 0x10140, panel at u 0x58 v 0x26; VLZ 0x15C10). Done (phase 7 session 37,
  shots `work/qa/shots/phase7/info_captain_wide.png`, `info_soldier_wide.png`, 12 W): the panel sprite calls go
  to `cap_panel` / `sol_panel` (ZMAP 0x800D5800, past ZMAP's end; `insert.GROW_LIMIT` keeps strings below it),
  which first draw pieces of the same texture over the panel (drawn earlier = on top): the class bar's end further
  right (covers the old label) and the label (with the level bar for `Lv`) further right. 隊長情報: `Lv` and level
  +16 px, class 12 cells; 兵士情報: class from x+4, `体` +9 px, HP +3 px (3 digits end at x+0x6C), class 12 cells.

## Code-built strings (phase 7, session 38; `tools/asm/text.asm`)

- **Talisman count** (EVENT@80091D10): EVENT 0x8009EB4C copies a fixed **42 bytes** of the line to 0x800D5760 and
  pokes the count at +0x0E as the low byte of a full-width digit (`addiu v0, s5, 0x4F`). Patched to an ASCII digit
  (`+ 0x30`) at byte 38 (`TALISMAN_DIGIT`); the English keeps its `0` there and fits 41 bytes + NUL
  (tests/test_build.py asserts both). Before, the 44-byte English was relocated and the copy cut its tail.
- **周目 lap label** (EXE@800600F4): EXE 0x800271DC..0x8002738C builds the **memory card directory title** (BIOS
  card manager, Shift-JIS only), not anything the game draws. Session 56: its strings stay Japanese (title, ０..９,
  周目, 　城, ：) and the old `run_order` reorder patch is gone; the no-lap pad (EXE@8001082C, also a castle-name
  entry shown as "---") is repointed to 0x800600EC by `text.asm` (docs/re/save.md).
- **Save slot line** `%-8s %1d/%02d/%1d C%02d` (EXE@80010ED0): sprintf'd at 0x800275CC, then copied **21 bytes**
  (0x8002FE64, a2 = 0x15) into the save header at 0x80085445; the list draws it into the 23 spaces of
  `%1d<23 spaces>Lv%02d %02d:%02d` (EXE 0x80010E58). "Castles %02d" needs 26: it stays "C%02d" (status.md).
- **、 separator** (ZMAP@80091C5C) is ", ": the same 2 bytes, so no buffer can overflow.
- **Name plates** (session 55): ZMAP name records at 0x800C90DC, 12 bytes each (u32 name, u32 kana reading, u8 name
  plate size, u8 reading plate size, in 12 px units; 0-35 generals, 37-65 castles, 68-75 places). The drawers at
  ZMAP 0x80095D50 (reading instead when 0x800C1D7C is set), 0x800969B4, 0x800973A4 (portrait label), 0x80097894
  draw the text at x - size*6 and the plate as size*12 px plus 8 px caps. `insert.zmap_plates` sets both sizes
  from the English widths (never below the original's), so "Kutani" no longer runs off its 24 px plate.
- **Battle-name plate** (TCCMN map records): sized to the name; 14 cells end just before the PUSH START plate,
  16 overlap it (`work/qa/shots/phase7/tact_map_14.png`). PUSH START's x is not an immediate in TACT's code
  nor a (x, y) halfword pair in its data.

## Build romdiff gate

`build.verify_bins` runs after every build's patches. `insert.bin_patches` logs every write per file
(`insert.WriteLog`): each string (in place or moved) and each reference word (incl. EXE words queued by overlays
and the KAKU heap word) with the bytes it replaces; room a string gives up (padding after it, a moved string's old
room, growth to `GROW_LIMIT`) is logged as free and must end as zeros, and a moved string may only take free room
(`take` raises otherwise). romdiff then fails on a wrong original byte, overlapping writes, a write overwritten
later (e.g. by the asm) and any changed byte outside the log and `build.ASM_RANGES`. TCCMN (rebuilt whole) keeps
`insert.bin_allowed`'s header + text-section spans. Every built `.EVE` is re-parsed against its original
(`build.eve_structure`: same op codes, each jump to the same op, every text argument a bank reference). A patched
file with neither spans nor a log fails. Tests: `tests/test_build.py` (stray byte, freed room, moved jump).

## Disc layout: grown files

`build.stage` moves a file that outgrows its sectors to the end of the data track (before the closing 150-sector
dummy) and leaves a `<dummy>` at the old LBA. Without that dummy mkpsxiso writes all-zero raw sectors there, and the
game's boot directory scan (EXE 0x800174xx: reads 32 sectors from each directory's LBA into a file cache at
0x80065540, 32-byte entries) hung on 読み込み中 when the hole sat right after the EVENT0 directory. Disc 1's data
track grows; its CD-DA track files keep their size (the cue is per-track files) and the title/opening ran fine.

## Renderer: single-byte characters (**verified** in-game, 2026-12-09)

- Op 85 sets window 2's text pointer (0x800D6328 = 0x800D6308 + 2*12 + 8) to the reader's buffer. EVENT 0x800A73C8
  (the typewriter, one character per 6 frames; circle completes the box) lays text out into a 40-byte x 3-row grid
  at 0x800D5810 (rows +0x28, +0x50), NUL after the last cell: bytes < 0x80 take one cell, x += 6 px; Shift-JIS
  x += 12; it wraps by itself when x + 6 passes the window width and moves 14 px down on 0x0D; 0x15 = end of box
  (0x0C clears). A 0x15 with more text after it waits for the button but does **not** clear: the text types on in
  the same row. `insert.paged` writes 0x0C after every such 0x15 (an extra English box, D13; verified session 53,
  E_00@0013B: the box clears and the next part starts at the top left).
- **The event box wraps by itself after 32 cells (192 px)** and shows 3 rows: English budget 32 x 3 per box
  (measured: `work/qa/shots/phase5/torture_ruler.png`, a 32-digit ruler ends inside the frame). A 4th row is not
  shown, so English must be pre-wrapped at 32 with at most 2 `\n` per box.
- Rows are drawn by EVENT 0x800A95FC -> EXE 0x8001CA44 (string drawer) -> 0x8001C5C4 (glyph lookup): 0x01-0x08 =
  colour, 0x10-0x13 = icons, 0x20-0x7F = half-width ASCII (index byte-0x20: u = (i>>2)*6, bit plane i&3, 6 px),
  0xA0-0xDF = half-width katakana (index byte-0x40), else a Shift-JIS pair (12 px).
- **Font: the game's own 6 px half-width ASCII** (decision D10). Torture line (every printable byte, 3 rows of 32):
  `work/qa/shots/phase5/torture_ascii.png`, all glyphs draw; 0x5C is `¥` (never use a backslash). g j p q y have
  real descenders since session 74 (D33, `docs/re/font.md`): drawn 2 px lower by glyph_drop / glyph_y in
  `tools/asm/text.asm` (hooks at 0x8001CB00 and 0x8001CB6C, stubs in reader 2's spare room at 0x8002E408).
- The "wrong glyphs" bug (`ABC` drew `モ`) was `text.asm` opening the EXE with header size 0x8000F800 - 0x800: both
  reader patches went 0x800 bytes late (over other code) and the original readers ran on the `1F lo hi 00`
  references. Fixed; `tests/test_build.py::test_asm_writes_only_its_ranges` guards it. Probe:
  `tools/lua/probe_grid.lua` (logs the grid as the game fills it; no debugger needed).
- In the prologue the mash route skips lines with no voice in ~50 frames (voiced lines wait for the voice); take
  shots every 10 frames (`warp.py --shot-every 10`) to catch a line.
