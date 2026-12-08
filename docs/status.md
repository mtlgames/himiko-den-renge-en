# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool next (phase 1 recon done 2026-12-08). Last build: none yet.
- **Done (phase 1):**
  - Step 0 setup; disc layout (`docs/re/files.md`); no earlier English patch; cold-boot New Game route
    (`tools/routes/newgame.txt`, `work/states/dlg1.sstate`, `docs/re/emulator.md`).
  - EVE scripts fully decoded (`docs/re/eve.md`, `tools/eve.py check`, 218 files, 16,244 unique strings).
  - Font (`docs/re/font.md`); other text sites, string pointer forms (`tools/strrefs.py`: pointer words + lui/addiu
    pairs), EVE size limits, heap layout and free-space candidates (`docs/re/text.md`).
  - Graphics survey (`docs/re/graphics.md`, list `docs/re/graphics_text.tsv`, 761 images with text): VLZ and DVE
    decoded by running the EXE's decoders in unicorn (`tools/vlz.py`), DVEB/TIM/LZD in Python (`tools/lzd.py` with
    compressor + test); static sweep of every image (`tools/gfxsweep.py`, `gfxsheets.py`, `gfxreview.py`), every
    sheet reviewed read-only.
- **Next:**
  1. Phase 2 debug tool: warp to any EVE script/scene from a cold boot (`tools/debug/warp.lua`, `scenes.tsv`),
     story flags, chapter cards, staff roll, game over, tactics battle, world map, KAKU battle, omake menu.
     EVENT.BIN loads `\EVENT%d\%s` by name (0x800936D0 sprintf, disc number byte 0x80060118): a name override there
     is the likely warp hook.
  2. Key findings for phase 5 (engine spike): `EVENT1/N0.EVE` is 58,160 bytes with 16-bit jump offsets, so English
     text must move out of the EVE files (text bank on the heap, 1.1 MB) or jumps widen; VLZ/DVE encoders are needed
     to replace name plates, cards and UI art; free-space gaps EVENT 0x800D99D0 (13.9 KB) and ZMAP 0x800D4FC8
     (45 KB) need a trap-fill test. Strings at odd addresses with no direct reference: `text.md`.
  3. Optional for phase 5: SJIS -> glyph routine and per-glyph widths (draw routine).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking.
  - Non-blocking (default taken, D5): keep as art the 火魅子伝 title logo, publisher logos, costume emblems (天) and
    diegetic scenery signs (BG shop banners, barrels, mahjong tiles); translate every other image with text.
  - armips needs 7-Zip to unpack (needed from phase 5).
