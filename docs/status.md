# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon in progress (Step 0 done). Last build: none yet (2026-12-08).
- **Done:**
  - Step 0: rom.sha1 (5 .bin), pre-commit hook (`tools/hooks`, rejects failing tests: checked), `tools/check.py`,
    guard hook (blocks the `sed -i` canary), `tools/skill.py`, PCSX-Redux in `tools/pcsx/`, SCPH-5500 BIOS, mkpsxiso
    2.30 and xdelta3 in `tools/`. Original disc 1 boots (`--smoke` ok), routes and Lua probes work. GUI keyboard
    check not done (headless worker).
  - Recon: no earlier English patch found. All three discs extract with dumpsxiso into `work/discN/tree`. Text
    encoding of the event scripts decoded (1-byte gojūon kana from 0x51 + SJIS kanji, half-width katakana). Notes in
    `docs/re/files.md`, `text.md`, `emulator.md`.
- **Next (phase 1, in order):**
  1. Fix the headless stall after New Game (`docs/re/emulator.md`); a dialogue box on screen is needed for the font
     and draw-hook work.
  2. Finish the 0x40-0x50 kana/punctuation codes and confirm the table on the draw path (hook the text renderer).
  3. EVE bytecode: op table and argument counts from the EXE interpreter; which ops hold jump offsets.
  4. Encoding of the other text files (EVENT.BIN, TACT.BIN, KAKU.BIN, ZMAP, VLY files, EXE), LZD decompression.
  5. Font: `HMKKNJ.DAT` format; text box size and orientation.
  6. Graphics-text survey (`docs/re/graphics.md`): NAMEDATA/FACEDATA/EVCGDATA/STAFF .CHM, BG TIMs, the vertical
     intro and loading cards, title. Static sweep of every image file.
  7. Free space / load-buffer limits for EVE files.
- **Open bugs:** none.
- **Waiting on the user:** nothing. (armips needs 7-Zip to unpack; non-blocking until phase 5.)
