# Text sites

## EVE event scripts

Encoding, op table, jump offsets and text ops: `docs/re/eve.md` (verified, parser `tools/eve.py`). The earlier
byte-pattern guesses in this file are replaced by it.

Size: 50,171 dialogue ops over three discs, 16,244 unique strings (OMAKE files repeat on every disc); disc 1
EVENT0 is the prologue, disc 2 EVENT1 and disc 3 EVENT2 the two halves of the story.

## Other text sites (Shift-JIS runs with kana, first scan; not yet read)

`EVENT.BIN` 209 runs, `TACT.BIN` 121, `KAKU.BIN` 93, the EXE 101, `ZMAP.BIN` 220, `ZMAP/*.DAT` ~80,
`KAKU/KS*.VLY` ~1,100, `PUPPET/*.VLY` ~520, `OPENING0.DAT` 13, `GRED.BIN` 4. The overlays (`*.BIN`) load at
0x800911B0, so their string pointers are 0x8009xxxx-0x800Dxxxx words or lui/addiu pairs (`tools/recon.py xref`).
Check per file whether strings are plain Shift-JIS or the EVE single-byte form. `TACTDATA/*.LZD` are compressed:
decompress before scanning.
