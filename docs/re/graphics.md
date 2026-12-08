# Graphics text survey (phase 1)

Static sweep of every image on the discs, 2026-12-08. The element list is `docs/re/graphics_text.tsv` (761 rows:
file, offset, decoder, size, language, use, reviewer transcription). Rebuild it with the commands below.

## Image formats (all **verified** by decoding to recognisable pictures)

| Format | Where | Decoder |
|---|---|---|
| `VLZ2`/`VLZ3` 4x4-block codec, 8-bit indices + RGB888 CLUT | every `*.VLY` (one image each), `OPENING/*.DAT`, `ZMAP/*.DAT` (offset table of blocks), `PUPPET/ITEMPIC.PCK`, 2 in `EVENT.BIN` | EXE 0x8001B330 (a0 = header, a1 = out; CLUT to 0x8001BAC0; yields via a callback when its time slice 0x8001BAB4 runs out) |
| `DVE ` compressed, 4- or 8-bit + CLUT | `*.CHM` archives (u32 offset/size pairs; FACEDATA entries hold several DVE sub-images), root `*.DVE` | EXE 0x8002D784 (a0 = block, a1 = pixels, a2 = CLUT); caller EVENT.BIN 0x800A3610 (name plate -> VRAM 0x3D8,0x70) |
| `DVEB` uncompressed: 16-byte header, big-endian CLUT, pixels | 97 entries of `EVCGDATA.CHM` (location cards etc.) | `tools/vlz.py` (no game code needed) |
| TIM (standard) | `BG/*.TIM`, 17 inside the EXE (読み込み中 cards, window parts), 198 `TACTDATA/*.LZD` | `tools/gfxsweep.py` |
| LZD (LZSS: u32 size, flag byte LSB-first, 1 = literal, ref = 2 bytes `len=(a&15)+3, dist=b|(a&0xF0)<<4`) | `TACTDATA/*.LZD`; 198 decompress to TIMs, `SCENE*.LZD` (117) and `TCCMN.LZD` to offset-table packs of map/unit data | `tools/lzd.py` (decompress + compress; `tests/test_lzd.py` round-trips the corpus) |

`tools/vlz.py` runs the EXE's own VLZ and DVE decoders in unicorn (MIPS LE). An encoder for VLZ and DVE is still
needed before any of those images can be replaced (phase 5): either re-implement the codec from the routine above
or store replacements as DVEB/raw where the loader accepts them (open).

**Not images** (no TIM/VLZ/DVE inside, `work/gfx/sweep1/skipped.tsv`): `KAKU/*.UPL` (3D polygon lists: fixed-point
vertices such as ±300; guess), `*.TRS/TRD` (transforms; guess), `*.UMP` (RGB-quad tables; guess), `SCENE*.LZD`,
`TCCMN.LZD`, `BG/BGINFO.BIN` (TIM name table), `TACTDATA/TCFILE.DAT` (index), `HMKKNJ.DAT` (font: `font.md`),
audio and FMV. None of these showed Japanese in a hex/SJIS scan (`text.md`).

## Commands

    python -X utf8 tools/gfxsweep.py work/disc1/tree --out work/gfx/sweep1       # 4,360 PNGs + index.tsv + skipped.tsv
    python -X utf8 tools/gfxsheets.py work/gfx/sweep1 --per 30                   # numbered contact sheets
    python -X utf8 tools/gfxreview.py work/gfx/sweep1 --chunk 8 --jobs 5         # read-only reviewer per chunk
    python -X utf8 tools/vlz.py FILE --scan | --off HEX --png out.png

Discs 2-3 share every image file with disc 1 except `STAFF.CHM`: disc 3 adds one credit image (`0x84884`:
編曲 神津 裕之). Each of the 153 sheets was opened by a reviewer (`REVIEWED:` lines in `work/gfx/sweep1*/review`).

## What has Japanese (counts = rows in graphics_text.tsv)

| Group | Rows | Content | Notes |
|---|---|---|---|
| `STAFF.CHM` | 414 | staff roll: one image per credit line/heading, 完 | D3: English credits. Names romanised (D2) |
| `TACTDATA/*.LZD` | 122 | tactics: unit name seals (伊雅, 組頭, 狗根国軍...), 勝利/敗北 banners | TIMs, LZD re-pack is ready |
| `NAMEDATA.CHM` | 78 | dialogue name plates: kanji name + katakana reading (日魅子/ヒミコ), 79 entries (entry 76 = the frame) | 96x32 4-bit |
| `EVCGDATA.CHM` | 78 | location cards (発掘現場, 国府城, 暗黒神殿...), date card (1999年 5月 九州), boss intro plates (天目 / 月輪将軍 / 四天王 / 九洲占領軍), ending story cards (第十三代火魅子...), omake menu (おんがく / イベント絵 / ムービー), battle HUD art (情報 道具 移動 方術 退却, 戦場ノ図, 準備中/準備完了), date-spot title, YOU WON!!/負け | some cards store tiles out of order; DVEB entries |
| `OPENING/*.DAT` | 18 | vertical prologue story cards over 滅/失 kanji (OPENING0/1), title logo 火魅子伝 + 恋解 subtitle, title menu (already English: Push START button, new game...), dev disclaimer card (本ソフトは開発中の為...), publisher logos 博報堂/アミューズ/RED | GAMEOVER.DAT has the game-over art |
| `KAKU/*.VLY` | 16 | status/army battle UI: 遅早元疲禁攻防, コンボ可, 気, kanji numerals, 引き分け/時間切れ/勝利/敗北/消耗率; effect textures with single kanji (怨, 凶, 呆 争) | |
| `PUPPET/*.VLY` | 13 | equipment/present menu art (外す 装備 攻 防 俊, 贈り物 心鏡 情報 記録 終了, 枚 年 月), mahjong tiles, omamori charm | a few tiny dev labels (48.32, センター) |
| `ZMAP/*.DAT` | 4 | world-map UI: 年 月 週 枚, army names 九峪軍団 伊万里軍団 ..., Lv 体 攻 防 俊, LOW/Hi; one dev note image (道の色0xF0予約) | |
| `FACEDATA.CHM` | 11 | 天 emblem on a costume, brush glyphs on hats/hoods | costume art, not text to translate (proposal below) |
| `BG/*.TIM` | 4 | diegetic signs: shop banners, sake-barrel labels, coin | scenery |
| EXE TIMs | 2 | 読み込み中 (loading) card, vertical and horizontal | |
| `EVENT.BIN` VLZ | 1 | 枚 counter label | |

Proposal (non-blocking, follows D5): translate every UI label, card, plate, banner and credit; keep as art the
title logo 火魅子伝 (no official English logo), the publisher logos, costume emblems (天), and diegetic scenery
signs (BG shop banners, barrels, mahjong tiles); dev-only images (disclaimer card, ZMAP note) are checked for
reachability before spending work on them.

## Still to do (later phases)

- Tour-based check at the marker build (phase 5/8): every screen whose Japanese did not change is either in this
  list or font text. Runtime-drawn labels in the overlays (menus built from the font) are text work.
- Which VRAM slot / palette each element uses, and the VLZ/DVE encoders.
