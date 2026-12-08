# EVE event scripts: bytecode, text encoding, offsets

Parser: `tools/eve.py` (`check` parses every `*.EVE` on the three discs and verifies every jump lands on an op
start: **verified** 218 files, 292,988 ops, 0 failing, 2026-12-08). Disassembly helper: `tools/recon.py`.

## Where the code is

- **verified** All `*.BIN` overlays (EVENT, ZMAP, TACT, KAKU, OPENING, STAFF) load at **0x800911B0**; the EXE's
  overlay table at 0x800528A8 (file 0x430A8) lists `name[32] + entry` (EVENT entry 0x80093600).
- **verified** Interpreter 1 (EXE 0x8002CB58), state struct at 0x8002D48C: `+0` script pointer, `+4` flag,
  `+8` op result, `+0xC` call-stack depth (stack at 0x8002D5A4), `+0x10` script base (jump offsets are relative to
  the start of the file), `+0x14` expression stack. Bytes < 0x80 dispatch through the EXE table 0x8002D5C4 (only
  0x00-0x1F valid); bytes >= 0x80 through the **current overlay's** table at 0x800B9C9C (EVENT.BIN).
- **verified** Interpreter 2 is a byte-for-byte copy at +0xFD8 (state 0x8002E464, readers 0x8002E2C4...), used by
  ZMAP.BIN with its op table at 0x800C9A6C. Only `ZMAP1.EVE` runs under it (dialect `zmap` in eve.py).
- Argument readers (interpreter 1): 0x8002D2EC s8, 0x8002D30C s16, 0x8002D338 s32, 0x8002D37C expression,
  0x8002D3A4 raw C string, 0x8002D3D0 text (expands to Shift-JIS into 0x8002D4A4).

## Ops

Low ops (top level only): `00` end, `01`/`05` `E J` (if not E goto J), `02` yield, `03 E` return value, `04` return,
`06 J` goto, `07 J` call, `08` nop, `09-10`, `15-1F` yield, `11-14` variable assign (`E` index, 1 byte `1C` +=,
`1D` -=, `1E` ++, `1F` --, other = assign, then `E` unless ++/--). `J` = 16-bit offset from the file start: **text
growth shifts every later target; insertion must re-parse and fix all J operands** (01, 05, 06, 07; the parser lists
them in `Op.jumps`).

High ops: the full table is `HIGH` / `HIGH_ZMAP` in `tools/eve.py` (codes b h w E S T). Ops found by scanning each
handler's calls into the readers, then fixed by the whole-corpus parse: 0x98 is always `E h E` (sub 5 jumps into
sub 6 after its first instruction); 0xD0-0xED (EVENT) share a no-argument stop handler.

Expressions (0x8002CD9C): recursive descent over tokens, each level consuming its token and returning the next.
`10 lo hi` immediate; `11-1F` variable bank (tok-0x11)*256 + index expression (the token after the index is
dropped); `24` opens a group (closing token dropped); `21` unary minus; binary `20 + 21 - 22 * 23 / 30 %`,
`29 == 2A < 2B > 2C <= 2D >= 2E !=`, `26 xor 27 and 28 or`; any op >= 0x80 may appear as a function call. A
top-level expression ends at a `00` token.

Text-bearing ops:
| Op | Args | Content | Count (3 discs) |
|---|---|---|---|
| 85 | T | dialogue / narration, ends `15 00` | 50,171 ops, 16,244 unique strings |
| 87 | E b S | choice list, options separated by 0x0D, same encoding as T | 200 unique |
| C0 | h h h S S S | three choice strings | 9 unique |
| F5 | S E | printf-like format, raw ASCII (`%d`) mixed with kana codes: likely debug (OMAKE horse race) | 10 |
| 9F, A0, A1, C1, B0 | S | ASCII file names / digit strings: **not text, do not translate** | |
| 8D | b h | speaker / portrait before a line (`8D 13 0A 01`) | |
| 9D | h b h | voice (`9D 1E 00 0D 2B 00`) | |

## Text encoding (reader 0x8002D3D0)

**verified** from the EXE table at 0x8002D644 (copy 2 at 0x8002E61C), checked against the first prologue lines on
screen (`work/qa/dlg1`):

| Byte | Meaning |
|---|---|
| 00 | end of string |
| 01-3F | passed through to the renderer as-is: `0D` new line, `15` end of box (wait for button), `12` circle-button icon (?), `09` (?), and plain ASCII `20` space `21` ! `28` ( `29` ) `3F` ? |
| 13 xx | escape: xx is passed through raw (used for ASCII letters `DISC`, half-width `｢ ｣ ｯ`) |
| 40-7F | table: `！？女…‥でをがぎだげごゃゅょっ見` then あ..ん in gojūon order (0x51-0x7D), 7E ば, 7F ぱ |
| 80-9F, E0-FF | Shift-JIS lead byte + trail byte (kanji, other kana) |
| A0-DF | table: `　。「」、・ダバビブベボャュョッー` then ア..ン (0xB1-0xDD), DE ど, DF ず |

Box layout: 1-3 lines per box (4 in 3 strings), up to 16 full-width characters per line (a handful of 24-32: check
them). English implication: the renderer already draws single-byte ASCII (`!`, `?`, `DISC`), so English can likely
be written as `13 xx` pairs or, better, by remapping single bytes in the reader; the font and per-glyph width decide
in phase 5.
