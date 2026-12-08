# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [files.md](files.md) | disc layout, which files hold what, cross-disc duplicates | verified (sha1 compare) |
| [eve.md](eve.md) | EVE interpreter, op table, expressions, jump offsets, text encoding, text ops, box size | verified (EXE tables + whole-corpus parse, `tools/eve.py check`) |
| [text.md](text.md) | text sites outside EVE, pointer forms, extraction results (pools, noise), EVE size limits, heap and free space | verified (xref, loaders, `tests/test_extract.py`); free-space gaps are candidates |
| [../text-format.md](../text-format.md) | the `script/` JSON format, ids, fields, `noise.tsv` | verified (`tools/extract.py check`) |
| [font.md](font.md) | HMKKNJ.DAT font, box size | verified |
| [engine.md](engine.md) | English engine: text banks in EVE files (asm + inserter), grown-file relocation, event text grid | verified in-game; single-byte glyph mapping open |
| [graphics.md](graphics.md) + [graphics_text.tsv](graphics_text.tsv) | image formats (VLZ, DVE, DVEB, TIM, LZD), static sweep, every image with text | verified (decoded; every sheet reviewed) |
| [flow.md](flow.md) | main loop, overlay switching, disc id, EVENT/ZMAP script loading, EVE variables, how the warp works | verified (disassembly + warp runs) |
| [save.md](save.md) | memory card save format, sums, save/load screen code, how the base card is made | verified (game-written saves diffed; an edited save loads) |
| [emulator.md](emulator.md) | boot timeline, New Game route, savestates | verified (runs in work/qa) |
