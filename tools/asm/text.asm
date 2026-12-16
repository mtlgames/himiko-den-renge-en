; English text engine patches (armips). Built by build.py into build/asm/; notes in docs/re/engine.md.
;
; Event text moves out of the EVE bytecode: every op-85 text argument becomes `1F lo hi 00`, a reference to a
; NUL-terminated string at file offset (hi*256+lo)*2 in a bank appended to the same EVE file (tools/insert.py).
; The bank holds the bytes the renderer gets (ASCII and Shift-JIS, already expanded), so the reader just copies.
;
; Input files (paths given on the armips command line with -strequ):
;   EXE      the disc's SLPS_018.9x: 0x800-byte header, file 0x800 loads at 0x80010000 (RAM = file + 0x8000F800)
;   EVENTBIN EVENT.BIN, load address 0x800911B0
;   ZMAPBIN  ZMAP.BIN, load address 0x800911B0

.psx

; Text reader replacement. Each interpreter has its own copy at a fixed offset (interpreter 2 = +0xFD8, used by
; ZMAP.BIN). Leaf, called only from the op-85 handlers (EVENT 0x800A2970, ZMAP 0x800B747C) as a C call, so the
; temporaries t0-t9 are free. Returns the text buffer in v0, advances the script pointer past the argument.
.macro reader, at, state, buf
    .org at
    .area 0x60, 0                 ; the original reader ran to at+0xBC; the rest holds stubs (below)
    lui     t2, hi(state)
    addiu   t2, t2, lo(state)
    lw      t3, 0(t2)             ; script pointer, at the argument
    lui     t4, hi(buf)
    addiu   t4, t4, lo(buf)
    move    v0, t4
    lbu     t6, 1(t3)             ; argument: 1F lo hi 00
    lbu     t7, 2(t3)
    lw      t8, 0x10(t2)          ; script base (the loaded file)
    sll     t7, t7, 8
    or      t6, t6, t7
    sll     t6, t6, 1
    addu    t6, t6, t8            ; bank string
    addiu   t3, t3, 4
@@copy:
    lbu     v1, 0(t6)
    addiu   t6, t6, 1
    sb      v1, 0(t4)
    bnez    v1, @@copy
    addiu   t4, t4, 1
    jr      ra
    sw      t3, 0(t2)
    .endarea
.endmacro

.open EXE, 0x8000F800             ; armips takes RAM - file offset: file 0x800 = RAM 0x80010000 (no extra -0x800)
    reader 0x8002D3D0, 0x8002D48C, 0x8002D4A4
    reader 0x8002E3A8, 0x8002E464, 0x8002E47C

; 軍団情報 row panel, wider (D15 relayout). ZMAP's panel loop draws each row as a left part (0x800AE82C: portrait
; frame, name bar) and a right part, a 0x4C x 0x26 sprite from u 0xB2 (sprite call 0x8009B25C(x, y, u, v,
; [sp+10] w, [sp+14] h, ...)) at x+0x4E. The stub draws that right part in two pieces, the second PANEL_GROW px
; further right, so the bars run on and the border closes the wider panel. Reached by `j` from ZMAP 0x800B0C28
; (the right part's jal) with the caller's stack arguments set; s0 = y, s1 -> this row's x offset, s2 = base x.
PANEL_GROW equ 0x36               ; 9 cells: name 12 at x+0x28, class 12 at x+0x76, count at x+0xC4, end x+0xD0
PANEL_SEAM equ 8                  ; texture column where the second piece starts (inside the bars)
    .org 0x8002D3D0 + 0x60
    .area 0xBC - 0x60, 0
army_panel:
    li      v0, PANEL_GROW + PANEL_SEAM + 2
    jal     0x8009B25C            ; piece 1: columns 0 .. GROW+SEAM+2 at x+0x4E (a0..a3 from the caller)
    sw      v0, 0x10(sp)
    lh      a0, 0(s1)
    move    a1, s0                ; load delay slot: a0 is not ready yet
    addu    a0, s2, a0
    addiu   a0, a0, 0x4E + PANEL_GROW + PANEL_SEAM
    li      a2, 0xB2 + PANEL_SEAM
    move    a3, zero
    li      v0, 0x4C - PANEL_SEAM
    sw      v0, 0x10(sp)
    li      v0, 0x26
    sw      v0, 0x14(sp)
    lui     v0, 0x800D
    lw      v0, 0x1004(v0)
    nop
    addiu   v0, v0, 0x9C
    jal     0x8009B25C            ; piece 2: columns SEAM .. 0x4C, right border included
    sw      v0, 0x34(sp)
    j       0x800B0C30
    nop
    .endarea
; Descenders (tools/font.py): the string drawer EXE 0x8001CA44 (every text sprite: EVENT, KAKU, ZMAP, TACT,
; OPENING and the EXE call it) draws each glyph as an 11-row sprite at the row's y (s5). The g j p q y cells are
; redrawn 2 rows higher with their tails in rows 9..10; these codes are drawn DROP px lower, so the body sits on the
; baseline and the tail uses the gap below (rows are 14 px apart). glyph_drop wraps the glyph lookup call and leaves
; the offset at sp+0x1C (the drawer's frame: the record it passes is sp+0x10..0x1B, saved registers start at
; 0x20); glyph_y stores y + offset. A Shift-JIS code is > 0xFF, so its trail byte never matches.
DROP equ 2                        ; must match DROP in tools/font.py
    .org 0x8002E3A8 + 0x60
    .area 0xBC - 0x60, 0
glyph_drop:                       ; a0 = character code, a2 = sp+0x10 (set in the caller's delay slot)
    move    t0, zero
    addiu   t1, a0, -0x67         ; g
    beqz    t1, @@low
    addiu   t1, a0, -0x6A         ; j
    beqz    t1, @@low
    addiu   t1, a0, -0x70         ; p
    beqz    t1, @@low
    addiu   t1, a0, -0x71         ; q
    beqz    t1, @@low
    addiu   t1, a0, -0x79         ; y
    bnez    t1, @@store
    nop
@@low:
    li      t0, DROP
@@store:
    j       0x8001C5C4            ; the glyph lookup returns to the drawer
    sb      t0, 0x1C(sp)
glyph_y:                          ; the drawer's ra is saved at sp+0x3C and reloaded before it returns
    lbu     t0, 0x1C(sp)
    nop
    addu    t0, t0, s5
    jr      ra
    sh      t0, -8(s0)            ; the sprite's y
    .endarea
    .org 0x8001CB00               ; was: jal 0x8001C5C4 (delay slot addiu a2,sp,0x10 stays)
    jal     glyph_drop
    .org 0x8001CB6C               ; was: sh s5,-8(s0) (delay slot sb v0,-0xC(s0) stays)
    jal     glyph_y
; Memory card directory title (EXE 0x800271DC..0x8002738C builds it at sp+0x20 for the BIOS card manager, which
; reads Shift-JIS only): its strings stay Japanese (docs/re/save.md). With no lap count it pads with EXE 0x8001082C,
; which is also a castle-name table entry the game shows ("---" in English); point that one pad at the two
; full-width spaces at 0x800600EC instead (the title gets 2 cells shorter, as the BIOS shows it). The mode word
; (s6: 会議, クリア or the castle name, all English now and shared with the in-game slot line) is left out of the
; title the same way: s0 = 0x800600EC here.
    .org 0x80027234               ; was: move a1,s6 (strcat's delay slot)
    move    a1, s0
; Save/load list line: the slot record (`%-10s %1d/%02d/%1d C%02d`, EXE@80010ED0, 21 bytes saved) is laid over
; `%1d<23 spaces>Lv..` (EXE 0x80010E54) one byte at a time, at most 20; 21 still leaves a space before "Lv".
    .org 0x80026AE0               ; was: slti v0,a0,0x14
    slti    v0, a0, 0x15
    .org 0x80027320               ; was: lui a1,0x8001 / addiu a1,a1,0x82C
    lui     a1, 0x8006
    addiu   a1, a1, 0xEC
.close

; ZMAP.BIN 軍団情報 row drawer (0x800B07D8..): the panels move left by PANEL_SHIFT (base x 0x142 - 22 * slide), the
; troop class column moves from x+0x54 to x+0x76 and the count from x+0x8E to x+0xC4, so the general's name gets 12
; cells and each class 12 (docs/re/engine.md §Wider panels).
PANEL_SHIFT equ 0x2E
.open ZMAPBIN, 0x800911B0
; World-map command ring label (ZMAP 0x80098148..): the label scrolls through a clip window (draw area x+8, w 0x18)
; on a plate of an 8 px cap, 2 middle pieces of 12 px and an 8 px cap; the strings are 0x24 px apart and move 3 px
; a step (a0 1..12). English needs 8 cells (script/bin/ZMAP.json pads the labels with leading spaces to centre them): window 0x30,
; 4 middle pieces, strings 0x3C apart moving 5 px a step, the whole label 12 px further left so it stays centred.
    .org 0x800981B4
    addiu   v0, v0, -0x20         ; was -0x14
    .org 0x80098298
    sll     v1, a0, 2             ; 5 * a0 (was 3 * a0)
    addu    v1, v1, a0
    addiu   a0, zero, 0x3C        ; was 0x24
    .org 0x8009834C
    addiu   a0, a0, -0x3C         ; the other string (was -0x24)
    .org 0x800983A4
    addiu   v0, zero, 0x30        ; clip width (was 0x18)
    .org 0x80098498
    slti    v0, fp, 4             ; middle plate pieces (was 2)
    .org 0x800AEAB8
    addiu   a0, zero, 0x7C - PANEL_SHIFT ; the selection arrow left of the panels (cursor mode 1, 0x800D19E9)
    .org 0x800B07FC
    addiu   v1, zero, 0x142 - PANEL_SHIFT
    .org 0x800B08A4
    addiu   a0, s2, 0x76          ; slot 1 class (or －－－－)
    .org 0x800B08FC
    addiu   a0, s2, 0xC4          ; slot 1 count
    .org 0x800B0964
    addiu   a0, s2, 0xC4
    .org 0x800B09C8
    addiu   a0, s0, 0x76          ; slot 2 class
    .org 0x800B0A10
    addiu   s0, s0, 0xC4          ; slot 2 count
    .org 0x800B0A34
    addiu   a0, s0, 0x76
    .org 0x800B0A70
    addiu   s0, s0, 0xC4
    .org 0x800B0C28
    j       army_panel            ; delay slot (sw v0, 0x34(sp)) stays

; 隊長情報 panel (ZMAP 0x800AFF78..0x800B0590): the `Lv` label is baked into the panel texture (u 0x58, v 0x26,
; 0x9A wide, tpage 0x140) right after a 9-cell class bar. cap_panel runs in place of the panel's sprite call and
; first draws two pieces of the same texture over it (drawn earlier = on top; the texts come before both): the
; class bar's end, CAP_SHIFT px further right (covers the old `Lv`), and `Lv` with the level bar, CAP_SHIFT px
; right. The level digits move with them, so the class gets 12 cells (x+0x2C .. x+0x74).
CAP_SHIFT equ 16
    .org 0x800B0014
    addiu   a0, s4, 0x76 + CAP_SHIFT ; level `%2d`
    .org 0x800B0514
    jal     cap_panel             ; general's panel (h 0x8A); then 0x800B055C draws its bottom edge (v 0xD0)
    .org 0x800B055C
    jal     cap_panel             ; s7 == 0: the leader's tall panel (h 0xAE); else the bottom edge, passed on

; 兵士情報 row panels (ZMAP 0x800AED60..0x800AF47C, three rows 0x24 apart, sprite u 0, v 0x68, 0x80 x 0x23, tpage
; 0x180): the class field ran 10 cells from x+8 to the baked `体`. Now the class starts at x+4 and `体` moves 9 px
; right, so it gets 12 cells (x+4 .. x+0x4C); the HP `%3d` moves 3 px right and still ends before the troop icon
; (x+0x6C). sol_panel draws the class bar's end 12 px further right and `体` 9 px right over each row panel.
    .org 0x800AEED4
    addiu   v0, s0, 4             ; class name x ([sp+0x40], all three rows)
    .org 0x800AEF34
    addiu   v0, s0, 0x5A          ; HP x ([sp+0x44])
    .org 0x800AF3A0
    jal     sol_panel
    .org 0x800AF3EC
    jal     sol_panel
    .org 0x800AF44C
    jal     sol_panel

; Past ZMAP's end: RAM to 0x800D59F0 is unreferenced (tools/insert.py GROW_LIMIT keeps strings below ZMAP_CODE).
ZMAP_CODE equ 0x800D5800
    .org ZMAP_CODE
    .area 0x100, 0
cap_panel:                        ; a0 = x, a1 = y 0x2A, a2/a3 = u/v, [sp+10]/[sp+14] = w/h; s0, s5, s6 are free
    li      v0, 0x26
    bne     a3, v0, @@plain       ; the bottom edge: draw it as is
    move    s5, ra
    move    s0, a0
    lw      s6, 0x14(sp)          ; the panel's height (no load delay issue: s6 is read at the end)
    addiu   a0, s0, 61 + CAP_SHIFT ; piece 1: texture columns 61..100 (class bar end) at x+77
    li      a1, 0x2A + 19         ; rows 19..30 (the second bar row)
    li      a2, 0x58 + 61
    li      a3, 0x26 + 19
    li      v0, 40
    sw      v0, 0x10(sp)
    li      v0, 12
    jal     0x8009B25C
    sw      v0, 0x14(sp)
    addiu   a0, s0, 101 + CAP_SHIFT ; piece 2: columns 101..135 (`Lv`, level bar) at x+117
    li      a1, 0x2A + 19
    li      a2, 0x58 + 101
    li      a3, 0x26 + 19
    li      v0, 35
    jal     0x8009B25C
    sw      v0, 0x10(sp)
    move    a0, s0                ; the panel itself, as the caller set it up
    li      a1, 0x2A
    li      a2, 0x58
    li      a3, 0x26
    li      v0, 0x9A
    sw      v0, 0x10(sp)
    sw      s6, 0x14(sp)
    move    ra, s5
@@plain:
    j       0x8009B25C            ; returns to the caller
    nop

sol_panel:                        ; a0 = x, a1 = y, [sp+10]/[sp+14] = w/h (also in s2/s1); s3, s4, s6 are free
    move    s3, ra
    move    s4, a0
    move    s6, a1
    addiu   a0, s4, 30 + 12       ; piece 1: texture columns 30..64 (class bar end) 12 px right
    addiu   a1, s6, 1             ; rows 1..15 (the first row, under the top edge)
    li      a2, 30
    li      a3, 0x68 + 1
    li      v0, 35
    sw      v0, 0x10(sp)
    li      v0, 15
    jal     0x8009B25C
    sw      v0, 0x14(sp)
    addiu   a0, s4, 68 + 9        ; piece 2: columns 68..81 (`体`) 9 px right, over the HP bar's start
    addiu   a1, s6, 1
    li      a2, 68
    li      a3, 0x68 + 1
    li      v0, 14
    jal     0x8009B25C
    sw      v0, 0x10(sp)
    move    a0, s4                ; the row panel, as the caller set it up
    move    a1, s6
    move    a2, zero
    li      a3, 0x68
    sw      s2, 0x10(sp)
    sw      s1, 0x14(sp)
    move    ra, s3
    j       0x8009B25C
    nop
    .endarea
.close

; EVENT.BIN's script buffer: malloc(0x10000) -> 0x20000 (the bank doubles the file; heap is 0x11B000 bytes).
; Its size is the `lui a0, 1` in the delay slot of the first malloc call (jal 0x8002EEC4 at 0x8009363C), stored at
; 0x800BAE88 and passed to the script load at 0x800936EC. The `lui a0, 1` at 0x80093644 is the next buffer's
; (0x800BAE8C, loaded with 0x800911BC's file): patching that one left N0 (77 KB) overflowing a 64 KB buffer and
; every N0 scene froze right after the load.
.open EVENTBIN, 0x800911B0
    .org 0x80093640
    lui     a0, 2

; Weekly talisman count (EVENT@80091D10): the line is copied (42 bytes) to 0x800D5760 and the count poked in as the
; low byte of a full-width digit at +0x0E (`addiu v0, s5, 0x4F`). The English has an ASCII digit at byte 38
; ("...this week: 0."), so the poke writes '0' + count there.
TALISMAN_DIGIT equ 38
    .org 0x8009EC1C
    addiu   v0, s5, 0x30
    sb      v0, TALISMAN_DIGIT(a0)
.close
