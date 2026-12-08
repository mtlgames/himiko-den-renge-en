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
| [text.md](text.md) | EVE text encoding (1-byte kana + SJIS kanji), message framing, script bytecode guesses, other text sites, font | encoding verified by decode; bytecode/pointers guessed |
| [emulator.md](emulator.md) | boot, title route, headless stall after New Game | verified (runs in work/qa) |
