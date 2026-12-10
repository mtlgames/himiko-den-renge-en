# Memory card saves (`tools/debug/save.py`, `tools/debug/save_layout.tsv`)

- **verified** One save = one 8 KiB block, directory name `BISLPS-01890` + 2-digit slot (`00`..). Block +0x04: the
  PS1 title (SJIS, e.g. `火魅子伝－恋解－１　　会議　　城０１　００：００`), +0x80..0x1FF icon frames.
  The title is built by EXE 0x800271DC..0x8002738C for the BIOS card manager only (Shift-JIS); the English build
  keeps its strings Japanese and leaves out the mode word: `火魅子伝－恋解－１　　　　　　　　　城０１　００：００　`
  (D27, `tools/asm/text.asm`).
- **verified** Block +0x200: record header (byte 3 = 1, then SJIS `会議`, `1/04/1` in-game date, `城01` castle).
  English build: `Council    1/04/1 C01` (21 bytes, EXE@80010ED0; mode word = 会議 / クリア / a castle name from the
  EXE 0x80052E88 table on the map). The save/load list overlays at most 20 of them on its line (EXE 0x80026AE0,
  patched to 21). Cards made by the original game still show `会議` in the English build: QA cards for the
  English tour are `work/saves/*_en.mcd` (base `evmode7 --build`, same image bytes).
- **verified** Two copies of the game image, block +0x280 and +0xB80, each 0x898 bytes, each followed by one byte:
  the sum of its 0x898 bytes mod 256 (diffed two game-written saves: v0.5 = 0x1234 moved both images and both sums
  by +70). The game loads a card whose first sum is broken (falls back to the second copy, not checked further).
- **verified** Image +0x8: EVE variable bank 0 (0x200 bytes, var 0.i at +0x8 + 2i) -> 0x80085E60. Bank 3 (turn
  counter v3.1) is not saved. Other fields from the EXE load routine 0x8001315C (`docs/re/flow.md`), not yet tested
  by edit: +0 overlay index, +6 disc, +0x208/+0x361/+0x3DC per-character tables.
- **verified** Image +0x4CB: gifts owned, u8 count per gift id (48) -> 0x80085DA0 (EXE load routine copies it in
  0x10-byte rows). Names and preference flags: EVENT.BIN table 0x800BACC8 (name pointer + u32 per gift); the
  贈り物 list (0x800D7088 ids, count 0x800D70BE) shows only ids with a non-zero count. Setting all 48 to 1
  (`work/saves/edit_items.mcd`) fills the list, and giving one plays the reaction (`menu_gift_list`).
- **verified** Image +0x500: money, u16 -> 0x800609F2 (`枚` on the council and map; 2222 showed as 2222枚).
  With 9999 (`work/saves/edit_rich.mcd`) the ring commands 練兵 偵察 攻撃 探索 誘い open; 移動 and 編成 still don't.
- **verified** Image +0x830: map 道具一覧 item counts, u8 x 96 -> 0x800872F0 (EXE load 0x80013738; 探索 adds a
  found item there, ZMAP 0x800A2D60, and a found gift to 0x80085DA0 instead). All 96 = 1 (`work/saves/edit_store.mcd`,
  scene `menu_map_store`) fills the list: name, x count, kind (戦術, 拡大...), a description line. Gifts (+0x4CB) do
  not show there. The 126-entry weapon/armour name table at 0x800C9620 (ZMAP) is read by the unit detail panel
  (0x800AF178, 0x800AF300, 0x800B0118).
- **verified** Image +0x3DC (-> 0x80085CC8, 12 bytes per character): the first six records rank the queen candidates;
  EVENT op F6 (0x8009E378, used by E_00) returns 1 + the index of the highest (u16 +4, then +0, +2).
- Image +0x4B0 (u32 -> 0x800609DC) is not money: it changes on its own while the map runs (timer or seed).
- **verified** Save screen: EXE 0x80025D64 (load screen 0x80025540), state in gp+0xF0. Callers: EVENT.BIN
  0x800B373C (mode 7), ZMAP 0x800ADEE4 (map menu 記録), KAKU 0x80094030; load from OPENING 0x80093724 and KAKU.
- How the base card is made: scene `evmode7` (EVENT.BIN mode 7 = save screen; New Game data, blank card in slot 1;
  the mash saves to slot 00) writes `work/qa/warp/evmode7/memcard1.mcd`. Copy it to `work/saves/base_n0.mcd`, then
  `save.py set work/saves/base_n0.mcd work/saves/edit_ok.mcd --var 5=4660 --var 10=-3` makes the card the `load2` and
  `menu_*` scenes use. `load2` asserts the edited values are in RAM after the load.
