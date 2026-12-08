# Disc layout and files

Extracted with `tools/mkpsxiso/.../dumpsxiso.exe -x work/discN/tree -s work/discN/layout.xml <cue>` (all three discs
dump cleanly, "ISO image dumped successfully"). EXE: `SLPS_018.90` / `.91` / `.92` (331,776 bytes each, identical
content check pending; PS-X EXE, pc0 0x8002EDF8, t_addr 0x80010000, t_size 0x50800).

**verified** (sha1 of every non-media file across discs, 2026-12-08): every shared file is byte-identical on all
three discs except `STAFF.CHM` (disc 3 is 92 bytes longer) and `SYSTEM.CNF` (exe name). So one translated copy of
each shared file can be written to all three discs. Event scripts differ per disc by folder:

| Folder / file | Disc | Contents (first look) |
|---|---|---|
| `EVENT0/*.EVE` | 1 (21 files), 2-3 (18) | prologue `A_00`, `E_00`, `ZMAP1` (disc 1 only); `OMAKE*` (bonus; identical on all discs) |
| `EVENT1/*.EVE` | 2 (81 files, 1.08 MB) | main story: `B_*` battle events, `CHR_*`, `FIE_C_*` (field/talk), `N0-N3` (narrative), `REN_C_*` (romance), `TANSAKU` (explore) |
| `EVENT2/*.EVE` | 3 (80 files, 1.11 MB) | same naming as EVENT1 for the second half |
| `EVENT.BIN` (297 KB) | all | Shift-JIS strings (209 runs): likely event/system tables |
| `TACT.BIN` (220 KB), `TACTDATA/*.LZD` (317) | all | tactics battle; `.LZD` = LZSS (`tools/lzd.py`): TIMs, SCENE map packs (`graphics.md`) |
| `KAKU.BIN` (292 KB), `KAKU/*.VLY/UPL/UMP/TRS/TRD` | all | KAKU (character/status?) data; `KSGR*`, `KSBK*`, `KSMG*`, `KSP*`, `KSSTATE*.VLY` hold SJIS runs |
| `ZMAP.BIN`, `ZMAP/*.DAT` | all | world map; `TEISATU.DAT` (scouting), `ETC.DAT` |
| `PUPPET/*.VLY`, `ITEMPIC.PCK` | all | sprite/puppet layouts with SJIS labels (names?) |
| `HMKKNJ.DAT` (65,536) | all | game font (name: HiMiKo KaNJi); not a plain 1bpp bitmap at 16 or 32 px rows; zlib ratio 0.84 (packed/compressed?) |
| `FACEDATA.CHM`, `EVCGDATA.CHM`, `NAMEDATA.CHM`, `STAFF.CHM` | all | image archives (offset/size pairs of DVE/DVEB images, `graphics.md`): faces, event CGs and cards, name plates, staff roll |
| `STAFF.BIN` | all | staff roll script |
| `OPENING.BIN`, `OPENING/OPENING0.DAT` | all | opening sequence (vertical kanji text seen in the attract intro) |
| `BG/*.TIM` | all | 102 backgrounds |
| `MOVIE/*.STR` | 15 / 6 / 3 | FMV (opening has no visible subtitles in the first look) |
| `VOICE/*.XA` | 42 / 227 / 259 | voice (game is voiced: watch for voice-wait hangs headless) |
| `GRED.BIN`, `*.DVE`, `license_data.dat` | all | misc |
