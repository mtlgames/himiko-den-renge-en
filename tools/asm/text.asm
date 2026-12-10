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
    .org 0x8002E3A8 + 0x60
    .area 0xBC - 0x60, 0
    .endarea
.close

; ZMAP.BIN 軍団情報 row drawer (0x800B07D8..): the panels move left by PANEL_SHIFT (base x 0x142 - 22 * slide), the
; troop class column moves from x+0x54 to x+0x76 and the count from x+0x8E to x+0xC4, so the general's name gets 12
; cells and each class 12 (docs/re/engine.md §Wider panels).
PANEL_SHIFT equ 0x2E
.open ZMAPBIN, 0x800911B0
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
.close

; EVENT.BIN's script buffer: malloc(0x10000) -> 0x20000 (the bank doubles the file; heap is 0x11B000 bytes).
; Its size is the `lui a0, 1` in the delay slot of the first malloc call (jal 0x8002EEC4 at 0x8009363C), stored at
; 0x800BAE88 and passed to the script load at 0x800936EC. The `lui a0, 1` at 0x80093644 is the next buffer's
; (0x800BAE8C, loaded with 0x800911BC's file): patching that one left N0 (77 KB) overflowing a 64 KB buffer and
; every N0 scene froze right after the load.
.open EVENTBIN, 0x800911B0
    .org 0x80093640
    lui     a0, 2
.close
