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
| `TACTDATA/*.LZD` | 122 | tactics: unit name seals (伊雅, 組頭, 狗根国軍...), 勝利/敗北 banners | done (s44): group `seals` (`gfx/seals.tsv`, `gfx.render_seal` / `render_tact_banner`, checked by `gfx.verify_tim_lzd`); DEFEAT in game (`docs/screenshots/phase8/tact_defeat.png`), seals preview only (`seals_preview.png`: their screen not found yet) |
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

## DVE format and encoder (phase 8, `tools/dve.py`)

Decoder EXE 0x8002D784. Header: `DVE ` (byte 3 = ' ' means compressed; any other byte is a raw copy, and only the
8-bit raw path is sane: the 4-bit one copies every other byte), u16 w, h, mode (0 = 4-bit, else 8-bit), ncol, 4
bytes kept; CLUT ncol u16 big-endian. Then per row: mask ops, then that row's literals. A row is w/2 units (4-bit:
one byte = 2 pixels, stored nibble-swapped; 8-bit: a little-endian halfword). A w/2-byte mask in the scratchpad
(zero at the start, kept between rows) gives per unit: 0 = next literal, which also goes into the next slot of a
255-entry cache (slots 1..255, wrapping to 1, kept for the whole image); m = repeat cache slot m. Mask op byte
`(kind << 6) | (n-1)`: kind 0 skip n, kind 1 XOR n units with one byte, kind 2 XOR with b, b+1.., kind 3 XOR with n
bytes (op table 0x8002DA60). `dve.encode` reuses slots greedily; it re-encodes all 2,583 disc-1 DVE blocks to the
same pixels and CLUT at about the original size (`dve.py test`; `tests/test_dve.py` runs NAMEDATA and the root DVEs).

## Redraws (phase 8, `tools/gfx.py`)

One TSV per group under `gfx/`, a renderer per group in `tools/gfx.py`; the build calls `gfx.patches` (every disc
carries the same archives) and `verify_bins` checks each rebuilt `.CHM` with `gfx.verify` (entry count, untouched
entries byte for byte, replaced entries decode with the same size/mode/CLUT, file not larger than the original:
the loader buffer is not yet checked). `gfx.py preview` writes original | English pairs and `compare.png` to
`work/gfx/out/<group>/`.

| Group | TSV | Status | Notes |
|---|---|---|---|
| names (NAMEDATA.CHM, 78 plates) | `gfx/names.tsv` | done (pilot, session 40) | The dialogue box shows only the top 16 rows (kanji row) inside its red bar (`a_00_0` f9900; shot `docs/screenshots/phase8/plate_himiko.png`). English: PT Sans Narrow Bold 14, the kanji row's grey ramp (0/2/5) + shadow 14, ink within x 5..90; the kana band gets the same name in gold (1/3/6). Entry 76 is the bar (kept). |
| loading (EXE TIMs 0x41140 card 64x96 8-bit, 0x42C18 banner 136x16 4-bit; same offsets on all discs) | code (`LOADING`) | card done (shot `docs/screenshots/phase8/loading_card.png`, a_00_0 f9300); banner drawn, **not yet seen in game** (find its screen: memory card / save?) | Card: the text column is rebuilt from the disc's own side: the disc is an ellipse (63x~57 px), fitted by least squares, and each covered pixel copies its point turned 90 degrees round it (the centre copies the flat red beside the strip; a circular-radius fill left lumps and no rim line at the strip's top and bottom), "Loading" PT Sans Narrow Bold 13 in the text's greys. Banner: diamonds kept, "Loading" PT Sans Bold with the per-glyph sheen (index 1 bottom-left .. 15 top-right). Pixels are written in place; `verify_bins` allows exactly the two pixel spans (`gfx.loading_spans`). |
| cards (EVCGDATA.CHM text over art, one TSV row per text piece) | `gfx/cards.tsv` | opening cards 0 (date), 2 (Excavation Site), 4, 5 (university) done, shot `docs/screenshots/phase8/cards_a00.png` (a_00_0 --build, f9600-f11400) | Erase rect: bright unsaturated pixels (style w: white ink; style k: also near-black, for black ink in a white rim) grown 2 px, inpainted onion-peel from the edge in; English PT Sans Bold, fitted into the box, 1 px rim, blended in RGB then quantised to the card's own CLUT (CLUT word 0 = transparent, used only for exact black). Untouched pixels keep their index. A block is stored as DVE or raw DVEB, whichever is smaller (noisy art: DVE can exceed raw). |

Event op `0x89 h` shows EVCGDATA entry h (A_00: `89 00 00` date card, `89 02 00` Excavation Site...). Entries
never named by a literal 0x89 (story cards 87/167/180, boss plates, the small vertical titles 222-227/251/253) are
reached another way (an expression argument or another op): find it before redrawing them. Found by literal:
143 date spot (FIE_C_01..15, discs 2/3), 230/231 battle HUD and 665-667 army cards (ZMAP1), 240 Oribe's letter
(OMAKE_13, CHR_13), 248-258 ending cards (E_00), 646-648 disc swap (OMAKE, OMAKE_B, C_29 disc 3, B_99 disc 2,
ZMAP1). Boss plates (41, 101, 103, 129, 159-176) are vertical name strips with grey filler blocks: the code
composites them; read that code before laying English out.

`chm_build` keeps the archive's layout (EVCGDATA is not in index order, entries 6/7 share a block, 16 gaps): a
new block goes back into its own slot when it fits, else at the end (archives over `gfx.WHOLE_MAX` = 1 MB are read
entry by entry, so they may grow: the date-spot banner 143 is appended); NAMEDATA (43 KB, maybe loaded whole: must
not grow; its plates outgrow their slots one by one) is repacked compactly. Text-card styles: t (whole card
redrawn: ending cards 248-258, in game `docs/screenshots/phase8/ending_card_tadami.png`, e_00_0 f13440; Oribe's
letter 240, not yet seen: OMAKE_13 on disc 1 stops at the disc-3 prompt, try chr_13_1 on disc 2) and d (dark ink on
paper: 143 This Week's Date Spot, FIE_C_* on discs 2/3, not yet seen). Session 42 styles p, b, r, o, i, x (see
`gfx.py` cards comment): disc swap 646-648, YOU LOST 142, army cards 665-667, HUD tutorial 230/231. Session 43
styles n (black ink on a wooden plate) and v (n turned to read top to bottom): omake menu 238 (Music / Event Art /
Movies / Extras plates) and 239 (its plate sprites; the kanji-numeral cells 一..九 〇 become digits 1..9 0).

In-game proof for any card: scene `evcg_N` (`tools/debug/mkscenes.py`) warps to OMAKE_B (the disc-swap prompt) with
its card op at 0x4F patched to `89 N`, so EVCG entry N shows full screen. In game so far (zoomed shots
`docs/screenshots/phase8/`): 0, 2, 4, 5, 143, 230, 231, 238, 240, 248-258, 646-648 (`disc_swap_N.png`), 665-667.
142 is a sprite sheet of a minigame (a clawed beast, heart counters, YOU WON!! / 負け cells), **not** the duel
loss: `game_over` (s44, `--frames 31000 --shot-every 30`) shows KAKU's 消耗率 / 敗北 (KSSTATE2.VLY, VLZ item) then
滅. Only EVENT.BIN and ZMAP.BIN name EVCGDATA; EVENT's loader 0x800B36AC(a0 dest, a1 entry) is called from 7 places.

**Story scrolls (session 45).** Two callers pass literals in hex: `addiu a1, zero, 0xA7` (167) at 0x800A566C and
`0x57` (87) at 0x800A58B4, both in task handler 0x800A5270 (type 21 of the task table 0x800BA3E4; task slots are
12 bytes at 0x800D6308: +0 type, +2 state, +4 x, +6 sub-state). Op `9E k` starts that task with state k: `9E 08`
= scroll 87 (ZMAP1 0x4F9B), `9E 07` = scroll 167, Chosa's letter to Tadami (C_18 0x80E, disc 3); `9E 06` ends it.
The scroll (0x800A792C) draws 21 strips of 16 px; image column c is at screen x = c + 304 - x, x running from
width + 304 down to -16, 1 px per 8 frames, with voiced narration (0x800157B4, pairs at 0x800921D4): the image
pans **rightward**, its right end entering first. English (cards style s): one word-wrapped paragraph box per
Japanese paragraph, laid right to left. In game: `docs/screenshots/phase8/scroll_87.png`, `scroll_167.png`
(scenes `scroll_87` / `scroll_167`: OMAKE_B's op at 0x4F patched to `9E k 08`).

**Location strips and boss plates (session 45).** Op `9A x y N` loads EVCG entry N to VRAM (pixels only); op
`9B x y u v w h` (six expressions) draws one column of it as a sprite. Each strip/plate shares its CLUT with one
background card shown first (222/74, 223-224/93, 226-227/98, 251-253/209, 41/40, 101/100, 103/102, 129/128,
159/158, 161/160, 163/162, 174/173, 176/175). Columns come from the scripts' 9B ops (B_00, C_00, N3, ZMAP1; 174
and 176 measured from the filler): every column is lettered on its own, turned to read top to bottom (style u).
In game: `docs/screenshots/phase8/strips.png` (scenes `strip_N`). 180 (session 46) is the same kind: N3 0x1723
(disc 3) shows card 523, `9A 0 0 180`, then four 9B columns (u 0/24/40/64, widths 24/16/24/24, heights
48/112/88/56) read right to left: 翌日 / 狗根国軍から / 天目の姿が / 消えた, white on a flat dark ground (style q: b
turned vertical): "Next day, / Tenmoku was gone / from the Kukone / army."; in game `strip_180.png` (scene
`strip_180`). 225 (320x239) is Himiko's portrait with no text: kept. Session 44: omake event-art menus 649-663 (style n, grow 2), 239's
coloured 一二三 marks -> coloured 1 2 3 (style c: coloured ink told from the wood by hue); scenes evcg_649/653/660/239. Calling the
ZMAP1 tutorial sections straight from a warp (`s0x0=07 lo hi`) stalls the emulator, hence the OMAKE_B route.

## Duel intro 対 (TCCMN, session 57)

The red 対 between the two cards of the TACT -> KAKU duel intro is a raw 48x48 4-bit image (no TIM header, so the
sweep missed it) inside `TACTDATA/TCCMN.LZD`, decompressed offset 0xDD08: section 2 is a list of image records
(u16 flag, u16 ?, u32 size, x, y, w, h in VRAM words) and this one goes to VRAM 576,64 (12x48 words). The gradient
lives in the indices (15 yellow top .. 5 red foot, low indices = dark edges). Found by VRAM dumps on `game_over`
f16700 (`tools/lua/probe_vram.lua`; the card shows ~f16650-16900, then a frozen copy at VRAM 512,256) and a shape
match of the screen's warm pixels against every 4/8-bit view of VRAM. `gfx.versus_patch` redraws it as "VS" over
the text build's TCCMN (`build.verify_bins` allows only that span); shot `docs/screenshots/phase8/duel_versus.png`.

## Credits (STAFF.CHM, session 46)

Not a (offset, size) CHM: a u32 offset table of 443 slots, then DVE blocks back to back. Slots 0-19 and 21-29 are
160x168 illustrations (0/11/21-29 share one block; disc 3's differ), slot 20 the 完 card (88x88 red seal), slots
30-442 one 192x16 4-bit plate per credit line (white Mincho on black; the green glow behind headings is drawn
separately). Disc 3 differs only in the illustrations and slot 437 (編曲 白川 雅, re-encoded), so the same TSV serves
every disc. `gfx/staff.tsv` (slot, jp, en, style): `gfx.staff_build` reletters each plate (style b, PT Sans Bold
11, whole plate) and rewrites the blocks in order, the table re-pointed; `gfx.verify_staff` (via `gfx.verify`)
checks slots, sharing, untouched blocks, size/mode/CLUT and that the file does not grow (size 12 grew it by 4 KB).
English: roles in English, names given-name first (D1) in Hepburn (D2), cast as "Role: Actor" with the glossary's
role names; readings of real names are best guesses where no romanisation is published (list in `docs/polish.md`).
Dump plates with `tools/staff_dump.py SLOT..`. Scene `staff1` plays the roll.

**Glows (session 58):** STAFF.BIN's line table at 0x80091FEC (file 0xE3C) holds 413 x (type, delay) for slots
30-442: type 0 name, 1 section (製作スタッフ, 制作スタッフ, 総合プロデューサー), 2 role heading, 3 company. A non-zero
type draws a second additive 192x16 sprite over the plate (STAFF 0x80091B5C..), CLUT row 482, from
`STAFF_BG.DVE` (192x48 8-bit, loaded to VRAM 512,0 at overlay init; v = (type-1)*16): orange, green, yellow glows.
The green (x 42-149) and yellow (56-135) strips were sized for the Japanese; `gfx.glow_patch` stretches them about
the plate centre to x 6-185 (English heading ink reaches 13-178), checked by `gfx.verify_glow`. No free VRAM beside
the strips (u 192-255 only; rows 48+ hold other images), so one width per type. Shot
`docs/screenshots/phase8/staff_glow.png`.

## Opening movie credits (MOVIE/HMM_20.STR, session 58)

The boot/title intro (scenes `title`, `omake_0`) is `MOVIE/HMM_20.STR`, **disc 1 only**: 320x160 MDEC v2, 1365
frames at 15 fps, 10 sectors/frame, 2336-byte "mixed" sectors as dumpsxiso writes them (XA audio interleaved,
stride 8). HMM_19 (end: forest, no text) plays just before it. Credits burned in, white on the dark forest; frame
numbers below are jPSXdec export indices (0-based):
- vertical cards, small stepped kanji drifting sideways ~2 px/frame, with fades: V1 総合プロデューサー 広井王子
  (~f6-60, top right, left of the logo, drifts left), V2 原作/シナリオ 舞阪洸 (~f50-110, drifts right),
  V3 キャラクター原案 大暮維人 (~f130-200, drifts left), V4 ゲーム音楽 林哲司 (~f180-260, drifts right, a road-sign
  collage fades in behind it). The 火魅子伝 vertical logo with 恋---解 (x ~255-305, y ~40-85) stays (D5 art), so
  any mask must exclude it.
- horizontal blocks on the right, static with fades: H1 (~f1146-1195) ゲーム制作 チャイム / ゲーム監督 松本憲之 /
  プログラム 吉田寛次 / ゲーム演出 茂木昌夫; H2 (~f1196-1255) アニメーション制作 グループ・タック / アニメーション監督
  外山草 / キャラクターデザイン 作画監督 東出太 / ビジュアルデザイン 小倉宏昌; H3 (~f1255-1300) 主題歌 「Pure Snow」 /
  作詞 佐々木ゆう子・山本英美 / 作曲 木根尚登 / 編曲 西脇辰弥 / 歌 佐々木ゆう子 / (パイオニアLDC); H4 (~f1301-1347)
  発行 over pink blossoms beside the 博報堂/アミューズ/RED logos (D5: logos stay; 発行 small, decide).
  English names and roles: `gfx/staff.tsv` (General Producer Oji Hiroi, Original Story & Scenario Ko Maisaka,
  Original Character Design Ito Ogure, Game Music Tetsuji Hayashi, Game Development Chime, Game Director Noriyuki
  Matsumoto, Programming Kanji Yoshida, Masao Mogi, Group TAC, Animation Director So Toyama, Character Design &
  Animation Supervisor Futoshi Higashide, Visual Design Hiromasa Ogura, Theme Song "Pure Snow", Lyrics Yuko Sasaki
  & Hidemi Yamamoto, Music Naoto Kine, Arrangement Tatsuya Nishiwaki, Vocals Yuko Sasaki, (Pioneer LDC)).
- Ranges above are approximate: pin them by scanning each frame's white pixels (min channel > ~100, max-min < 40)
  in the card's region; bboxes every 6 frames were V1 x 250->200 over f24-54, V2 x 41->117 over f74-110.

**Tool chain (verified):** jPSXdec v2.0 in `tools/jpsxdec/jpsxdec_v2.0/` (gitignored; from
github.com/m35/jpsxdec/releases v2.0 `jpsxdec_v2.0.zip`), Java 17 at `~/.jdks/ms-17.0.21.0.2/bin/java.exe`. It reads
the 2336-byte file directly (no 2352 conversion): `java -jar jpsxdec.jar -f HMM_20.STR -x h.idx` (item 0 = video,
item 1 = XA), export `-x h.idx -i 0 -vf png -noaud -dir out` (10 s, `HMM_20.STR[0][NNNN].png`), replace `-x h.idx -i 0
-replaceframes r.xml` with `<str-replace version="0.3"><replace frame="1160">f.png</replace></str-replace>`
(also `<partial-replace frame=".." tolerance=".." rect="x,y,w,h">` re-encodes only changed macroblocks). Tested on a
copy: the file keeps its size and only that frame's ~9 sectors change. ffmpeg's psxstr demuxer needs 2352-byte
sectors (add sync + header per sector) and is not needed.
**Done (session 59):** `tools/fmv.py` + `gfx/fmv.tsv` (one row per card: frames, search rect, logo keep rects,
English area, drift s/d, font, lines). Pinned ranges (jPSXdec indices, fades included): V1 12-75, V2 60-120,
V3 104-165, V4 150-206, H1 1140-1195, H2 1192-1253, H3 1254-1299 (hard cut in), H4 1300-1349. What worked:
- Text = white top-hat (9x9) > 28, near-neutral (max-min < 32) and bright (> 110): the forest is green, so plain
  "bright low-saturation" or a top-hat alone grab leaves and bark. Bracket strokes and the thin ー of vertical text
  are dimmer: pixels lit in >= 70% of the solid frames (drift-compensated) within 5 px of the text join the mask.
- Fades are too dim to detect alone over bark: the mask of a fading frame is the nearest solid frame's, moved by
  the fitted drift (x linear in the frame, ~2 px/frame for V1-V3, 1.66 for V4), and the English alpha is the mean
  top-hat under that predicted shape over the solid frames' (minus a floor of 6).
- The logo (lit pixels of frame 8 inside the keep rects) is restored from frame 8 before inpainting; left as it
  was, Japanese strokes crossing its side marks bled white into the fill.
- English: PT Sans Bold 10 (H2 PT Sans Narrow Bold 10), white with a soft down-right shadow (holds over the bright
  leaves); drifting cards drift with the Japanese, shifted as a whole to stay left of the logo. ゲーム演出 =
  "Scene Direction", 発行 = "Published by" (company logos kept, D5).
- jPSXdec `-replaceframes` re-encodes the 470 frames in ~15 s; 3545 video sectors change, XA audio untouched.
  `fmv.verify` (build.verify_bins) holds it to that; the result is cached in `work/fmv/cache/<key>.STR` (key =
  original + tsv + script + fonts), so builds need Java/jPSXdec/OpenCV (`pip install opencv-python-headless`) only
  when one of those changes.
- In game: scenes `title`/`omake_0` reach V1-V4; H1-H4 play at ~f14160-14880 of `warp.py title --frames 15100`.
  Shot `docs/screenshots/phase8/fmv_credits.png` (review agent: ok).

## Movie subtitles (session 71, `tools/fmvsub.py`, D31)

22 distinct STR files (disc 1: HMM_00-04, 12-21; disc 2: 02, 03, 05-08; disc 3: 09-11; 02/03 are byte-identical
on discs 1 and 2). All are 320x160 MDEC v2 at 15 fps (10 sectors/frame, all intra frames), stereo XA 37800 Hz.
Speech is in 9: HMM_01 (prologue: museum storeroom, the mirror), 04 (Kutani at sunset), 05/07/08 (the Biwajima,
captain Heihachiro), 09 (Tenmoku kills Korai), 10 (Shigaraki at the Demon World's spring), 11 (Kyo, Yanbaru),
19 (ending: "I'm back... Himiko"). HMM_20 (opening) and 21 carry sung vocals only; the rest are music/effects.
None of the movie lines are in the event scripts.
- **How the lines were found** (session tools, not committed): jPSXdec item 1 -> WAV; Demucs `htdemucs_ft
  --two-stems=vocals`; speech regions = vocal-stem RMS within 32 dB of its 99th percentile, gaps < 0.4 s merged;
  faster-whisper large-v3 (`language=ja`, VAD off, `condition_on_previous_text=False`) on the whole stem and on
  each region, then again on unclear clips with an `initial_prompt` of the names (九峪、日魅子 / 天目、鋼雷 /
  紫香楽、帖佐、回青): that turned "九州正々ととごう" into 征西都督府 and "東西 海星" into 帖佐、回青. Whisper
  hallucinates stock phrases on music and screams (ご視聴ありがとうございました, おやすみなさい, 次回予告): any
  segment with no_speech_prob > ~0.6 was ignored. Speakers: who is on screen across the region, the median pitch
  (Himiko ~230 Hz, Kutani ~120, Tenmoku ~170-210, Korai ~140) and the dialogue's logic; HMM_01's last shout
  (Whisper "スタミー") is Himiko reaching out, 九峪ーっ.
- **Rendering:** see the fmvsub.py docstring. Full-frame `replace` keeps the text sharp (decoded subtitle band
  vs the rendered PNG: PSNR >= 33.8 dB in every movie, median ~40); `partial-replace` with a rect left the new
  macroblocks smeared and half-transparent. The picture above the band re-encodes at ~42 dB. Files keep their
  size; only the video sectors of subtitled frames change, audio is byte-identical (`fmvsub.verify` in
  `build.verify_bins`). Cache: `work/fmv/cache/<movie>_<key>.STR`; source frames: `work/fmv/src/<movie>/`.
- **In game:** warp `a_00_0 --build --frames 20000` plays HMM_01 from ~f15400 (movie second t at ~f15940 + 60t);
  `docs/screenshots/phase9/fmv_subs_ingame.png` shows its lines on cue. Other movies were checked in decodes of the
  built files only (same encoder path).

## VLZ format and encoder (session 47, `tools/vlzenc.py`)

Read from the decoder EXE 0x8001B330 (state block 0x8001BCC0, CLUT out 0x8001BAC0, history-list base pointer
0x8001BAB0 / limit 0x8001BAB4 / callback 0x8001BAB8 set by 0x8001B9BC/0x8001B9D8). Header: `VLZ2`/`VLZ3`, u16 w
0x14, h 0x16, u16 0x18 (0 = CLUT entries 0, 16, .., 240 forced to 0, i.e. transparent), u32 offsets from the header:
0x20 CLUT (RGB888 -> 15-bit, a colour that comes out 0 becomes 1), 0x24 literals, 0x28 bit stream A, 0x2C u16 LE
refs, 0x30 bit stream C, 0x34 bit stream B, 0x38 2-bit stream. VLZ3: 0x44 STP bit stream over the CLUT (0 = none),
u16 at 0x48..0x4E (kept), 0x50 colour count (VLZ2: 256). 0x3C (VLZ2 and VLZ3; 0 = none): a `UAD\0` table the
decoder never reads but the game does (KAKU: the sprite rects of the duel HUD; length = big-endian u16 at +10,
true for all 1470 tables on the 3 discs). Originals lay out header, CLUT, streams, UAD, STP, every section and the
block end 4-aligned; the encoder copies UAD and STP and keeps that layout (session 50: dropping UAD lost the whole
KAKU HUD, open bug 3). Bit streams MSB first. Per 4x4 block, block rows top
down: A = 1 new block (its output address goes on the history list): B = 0 16 literal bytes, B = 1 a 2-bit block
(C = 1 reads a new 4-byte palette from the literals first, C = 0 keeps the last), 4 bytes, leftmost pixel in bits
7-6. A = 0 copies history entry r, 2-bit code: 0 = last r, 1 = the one before, 2 = last + 1, 3 = u16 from refs.
The encoder (exact-match dedup, palette blocks for <= 4 colours) re-encodes all 770 disc-1 VLZ blocks to the same
pixels and CLUT (`vlzenc.py test`, unicorn), never larger and with the same history length (the game's history
buffer size is not known, so a redrawn image should not add many new blocks).

Packs (`OPENING/*.DAT`, `ZMAP/ETC.DAT`, GAMEOVER.DAT) are a u32 offset table (count = first offset / 4) then the
blocks. Group `vlz` (`gfx/vlz.tsv`: file, hex offset, then the cards columns) reletters any block with the cards
renderer (`gfx.render_card_pixels`) and rebuilds the pack (`gfx.vlz_pack`, checked by `gfx.verify_vlz`: same entry
count, size and CLUT, file not larger). Done: the five game-over cards (GAMEOVER.DAT: 滅 x4 with the 耶麻台国復興の夢
は / ついえた line plus the reason, 失 = time ran out), new style g for paragraphs over the dark red art.

## Still to do (later phases)

- Tour-based check at the marker build (phase 5/8): every screen whose Japanese did not change is either in this
  list or font text. Runtime-drawn labels in the overlays (menus built from the font) are text work.
- Which VRAM slot / palette each element uses. VLZ rows done since: KAKU KSSTATE/KSSTATE2/KSP000 (duel UI),
  PUPPET HMK_EQP/HMK_NAI/HMK_PREZ and EVENT.BIN 枚 (session 52, D25; EVENT.BIN's block rewritten in place:
  `gfx.VLZ_EMBED`, romdiff span `gfx.vlz_spans`) (ZMAP/ETC.DAT 0x3060/0x10140/0x15C10 done session 51, D24: style a on 0x10140
  because inpainted style w grew the block past the original and ETC.DAT may not grow; style h = pixel font on a
  textured ground, ground voted from mid-tone colours only). OPENING0 disclaimer (entry 4 of the file's 6-word
  offset table, VLZ3 320x240 at 0xDE1C, 本ソフトは開発中の為…): **unreachable, kept Japanese** (session 68). A
  24,000-frame cold boot of the original with no input (logos, intro movie, title, attract loop) never shows it:
  each shot diffed against the decoded block, the closest is a black frame (mean 3.56), while entry 3 (publisher
  logos) matches its shots at 0.26 under the same test; New Game from the title (scene title_menu, toured) does not
  show it either.
