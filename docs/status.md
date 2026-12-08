# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon in progress (Step 0 done). Last build: none yet (2026-12-08).
- **Done:**
  - Step 0: rom.sha1 (5 .bin), pre-commit hook (`tools/hooks`, rejects failing tests: checked), `tools/check.py`,
    guard hook, `tools/skill.py`, PCSX-Redux in `tools/pcsx/`, SCPH-5500 BIOS, mkpsxiso 2.30 and xdelta3 in `tools/`.
  - Recon: disc layout (`docs/re/files.md`); no earlier English patch.
  - Emulator: the "stall after New Game" was a bad FMV-adjacent savestate. `tools/routes/newgame.txt` reaches the
    first dialogue box from a cold boot in ~23 s; `work/states/dlg1.sstate` is on it (`docs/re/emulator.md`).
  - EVE scripts fully decoded (`docs/re/eve.md`): interpreter in the EXE, op tables in the overlays (EVENT and ZMAP
    dialects), expression grammar, 16-bit jump offsets from file start, text ops 85/87/C0/F5, the complete
    single-byte table (0x40-0x7F, 0xA0-0xDF), ASCII pass-through and 0x13 escape. `tools/eve.py check` parses all
    218 EVE files with every jump on an op start (also a test in `tests/test_eve.py`). 16,244 unique strings.
  - Overlays all load at 0x800911B0 (`tools/recon.py` = disassembly/xref over EXE + overlay).
  - Font (`docs/re/font.md`): HMKKNJ.DAT = four 1-bpp planes in one 4-bpp 512x256 texture at VRAM (896,256);
    half-width ASCII incl. lowercase exists (6x12), full-width 12x12. Box: 3 lines x 16 full-width (= 32 half-width).
  - Other text sites (`docs/re/text.md`): plain SJIS in the EXE and EVENT/ZMAP/TACT/KAKU.BIN; VLY/DAT hits are image
    noise. `tools/sjscan.py` lists runs.
- **Next (phase 1, in order):**
  1. Graphics-text survey (`docs/re/graphics.md`, skill `references/graphics.md` §Survey): NAMEDATA/FACEDATA/EVCGDATA/
     STAFF .CHM (name plates such as 日魅子 are graphics), BG TIMs, location cards (発掘現場), the vertical intro
     (OPENING/*.DAT) and 読み込み中 card, title roundel, map captions. Static sweep of every image file plus shots.
  2. Free space / limits: EVE load buffer size per file (find the file loader's buffer in 0x800A25BC's caller), free
     space in each overlay for relocated SJIS strings, EXE free space.
  3. Overlay/EXE string pointer forms: xref a sample string in each overlay (lui/addiu pairs vs tables).
  4. LZD format (TACTDATA), and OPENING.BIN/GRED.BIN/STAFF.BIN/OPENING DAT text samples.
  5. Optional for phase 5: the SJIS -> glyph index routine and per-glyph widths (draw routine).
- **Open bugs:** none.
- **Waiting on the user:** nothing. (armips needs 7-Zip to unpack; non-blocking until phase 5.)
