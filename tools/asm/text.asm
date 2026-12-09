; English text engine patches (armips). Built by build.py into build/asm/; notes in docs/re/engine.md.
;
; Event text moves out of the EVE bytecode: every op-85 text argument becomes `1F lo hi 00`, a reference to a
; NUL-terminated string at file offset (hi*256+lo)*2 in a bank appended to the same EVE file (tools/insert.py).
; The bank holds the bytes the renderer gets (ASCII and Shift-JIS, already expanded), so the reader just copies.
;
; Input files (paths given on the armips command line with -strequ):
;   EXE      the disc's SLPS_018.9x: 0x800-byte header, file 0x800 loads at 0x80010000 (RAM = file + 0x8000F800)
;   EVENTBIN EVENT.BIN, load address 0x800911B0

.psx

; Text reader replacement. Each interpreter has its own copy at a fixed offset (interpreter 2 = +0xFD8, used by
; ZMAP.BIN). Leaf, called only from the op-85 handlers (EVENT 0x800A2970, ZMAP 0x800B747C) as a C call, so the
; temporaries t0-t9 are free. Returns the text buffer in v0, advances the script pointer past the argument.
.macro reader, at, state, buf
    .org at
    .area 0xBC, 0                 ; up to the interpreter state that follows the original reader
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
