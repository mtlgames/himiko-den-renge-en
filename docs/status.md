# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. **v1.2 released (session 75)** on the private repo (GitHub release v1.2, owner asked: "prepare
  release and publish, keep repo private"). `release/Himiko-den_Renge_EN_v1.2.zip` (SHA-1 490def7b, 43,100,318
  bytes): patches disc 1 track 1 748cf90a, disc 2 c052d186, disc 3 e606bdfe; patched sha1 0c58061c / 9764b302 /
  6f18e0f7 (build 52605f39). New since v1.1: descenders (D33, s74) and D34 below. Gates: full re-tour of the
  descender build (286 scenes + 12 stress, 863 sheets reviewed), ZMAP/TACT scenes re-toured on the final build,
  gate waived for the rest (only ZMAP/TACT strings changed); story 120/120, cover 38,325/38,327, bincover 0
  failing (TACT compaction moved strings: re-probed battle_n_move + tact), boxes 0, 91 tests, smoke ok.
- **Session 75 (v1.2):** (1) **Inlined fixed-size copies (D34, engine.md §Relocated strings):** 18 ZMAP/TACT
  strings are copied with sizeof(Japanese) bytes, so longer English was cut with no NUL since v1.0 (turn-end prompt
  "Are you s", Takatora's council call closed half-typed instead of waiting, stat labels "Stami"+junk). Reworded to
  fit; `insert.bin_patches` now refuses longer English, `tests/test_insert.py` replays every copy; batches.py
  GLOSSARY_WAIVED for the 回青/蛇渇 prompt. Checked in game: `work/qa/shots/s75/inline_copy_fix.png`. Fortune,
  smith, Shigaraki-prompt and TACT retreat lines have no tour scene: covered by the replay test only.
  (2) Warp: evmode rows get the N0 poke 0x800537D8=0 (evmode1 crashed in N0's proposal on the build). (3) Tour
  note: save-list scenes must use the `_en.mcd` cards (`--sav work/saves/edit_ok_en.mcd`, `stress_max_en.mcd`),
  or the original card's 会議/城 title shows (D27). Open: movie-subtitle reviewer pass (s71) still not done.
- Release **v1.1** prepared (session 73), superseded by v1.2, not published: `tools/release.py --version 1.1` exits 0 ("RELEASE OK"):
  `release/Himiko-den_Renge_EN_v1.1.zip` (SHA-1 b9a64099, 43,101,319 bytes) = 3 xdelta patches (disc 1 track 1
  13.8 MB, disc 2 7.1 MB, disc 3 22.2 MB; tracks 2-3 unchanged) + README.txt, each patch re-applied to the clean
  original and compared (patched sha1 0a2cc442 / 356c8e3a / 05991edb). New since v1.0: movie subtitles (s71) and
  the loading-card edge fix (s72); the re-encoded movie frames make the patches ~4.6x bigger than v1.0's 9.4 MB.
  Visual gate **waived** for build 60ba7138 (`qa_gate.py waive`): no text changed, both changes checked in game
  (s71, s72). Other gates as s70: tests 86 passed, smoke ok, jp_left 0 unintended, story 120/120, cover
  38,325/38,327, bincover 0 failing, boxes 0. v1.0 zip kept beside it. Not published: `gh release create` is the
  owner's call.
- **Session 74 (descenders, D33; not released, not committed at session end unless the owner says so):** g j p q
  y now hang below the baseline in all text: `tools/font.py` redraws the five HMKKNJ.DAT cells 2 rows higher with
  2-row tails, `tools/asm/text.asm` glyph_drop / glyph_y draw those codes 2 px lower (string drawer EXE 0x8001CA44,
  every overlay uses it); build.verify_bins checks the font bit-exactly, new `tests/test_font.py`. Checked in game:
  3-row test line in the event box (`work/qa/shots/descenders/n0_qa_zoom.png`, tails clear of the frame), menus
  menu_equip/gift_list/map_store/map_info/save and battle_skill (12 px-pitch ability list: tails end just above
  the next row, legible). Build: disc 1 track 1 sha1 9ae1ccb0, disc 2 4b30fdc5, disc 3 bb1c8967; smoke ok, check
  green. **Before a v1.2 release:** code + font change = full re-tour (`qa_gate.py scope`), then release.py.
  `docs/re/font.md` corrected: the font is two 256-wide pages, rows 11 px.
  **n0_1 freeze: diagnosed, a warp artefact, not a translation bug.** `warp.py n0_1 --build` stops at frame
  ~10500 after "That concludes the report." (v1.0, v1.1 and this build alike). `tools/lua/probe_freeze.lua`
  (--debugger) caught the pause at pc 0x8002FF1C, inside sprintf (0x8002FED4), called from EVENT 0x8009F12C with
  format pointer a1 = 0x31303038 ("8001", stack text). The council's "next target" proposal picks an advisor from
  heroines 1-6 who have joined (byte +0x28 of each 0x38-byte record at 0x80053778 != 0xFF) and indexes the 18
  proposal lines (table 0x80091A04, copied whole to sp+0x38) as (advisor-1)*3 + rand()%3. The warp starts N0 from
  bare New Game memory: all six bytes are 0xFF (RAM dump `work/qa/warp/n0_1_freeze/freeze_ram.bin`), the
  candidate count is 0, `blez s6` (0x8009EFA0) skips the pick, advisor = 0, index -2, garbage format string. The
  game has no guard there (original code, untouched by the build); real play reaches the first council with
  heroines joined. The pointer table and the switch table (0x80091E00) are intact in the build. Not known: why
  today's runs reach the proposal while the s70 tour and the original-disc run sat on the report box with no
  arrow (the branch at N0 0x3321 differs: original took 0x3349). **Fixed in the warp:** `mkscenes.py` family
  "N0" pokes 0x800537D8=0 (heroine 1 joined; 0x00 is what Kutani's and Kiyomizu's records hold in a real save);
  n0_1 and n0_2 now run to 12500 on the build, n0_1 plays Imari's proposals ("let's attack Kanoya Castle next")
  and leaves the council (`work/qa/shots/descenders/n0_proposal.png`). The proposal is op FA case 2 reached via
  `FA 8`, used only by disc 2's N0 (no other EVE has it). Side effect: FA 0 adds joined members to the weekly
  talisman count, so the warp shows 4 instead of 3.
- **Session 71 (FMV subtitles, D31):** The owner asked for subtitles on the movies. 22 distinct STR files, speech
  in 9 (HMM_01 04 05 07 08 09 10 11 19); 89 lines in `gfx/fmv_subs.tsv` (time, speaker, jp, en), burned in by
  `tools/fmvsub.py` (build.py patches + verify_bins; white PT Sans Bold 14, black outline + shadow, no box).
  Lines found with Demucs vocal separation + faster-whisper large-v3, speakers from frames + pitch + the event
  script (method: docs/re/graphics.md §Movie subtitles). Not subtitled: screams/battle cries, the sung vocals of
  HMM_20/21. Checked: preview sheets of every line (`tools/fmvsub.py preview`), decoded rebuilt files (subtitle
  band >= 33.8 dB), HMM_01 in game (`work/qa/shots/phase9/fmv_subs_ingame.png`), smoke ok, check green
  (new `tests/test_fmvsub.py`). Build: disc 1 track 1 sha1 34b57c6f, disc 2 acb27f65, disc 3 fec1dc63.
  README + release.py README template list the subtitles. Shipped in v1.1 (session 73). The movie lines had no reviewer pass: a
  `translate-retro-game:reviewer` read of `gfx/fmv_subs.tsv` is the open follow-up, plus an in-game look at a
  disc 2/3 movie (scenes reaching HMM_05-11 not mapped yet).
- **Session 72 (loading card edge):** The owner saw the red disc's edge lumpy where the text column was inpainted
  (`work/qa/shots/phase8/loading_compare.png`). Cause: the disc is an ellipse (63x~57 px) but the fill went by
  circular radius. `gfx.render_card` now fits the ellipse and copies each strip pixel from its point turned 90
  degrees round it; rim line continuous, no lumps. Re-shot `loading_compare.png` and `loading_card.png` (warp
  a_00_0 --build, f9300). All 3 discs rebuilt (EXE changed): disc 1 track 1 sha1 0a2cc442, disc 2 356c8e3a,
  disc 3 05991edb; check green. The v1.0 zip predates this too.
- **Session 70 (phase 9 done):** Sessions after 69 (commits 8164cff, 89272d6) did the polish pass b295-b380 (every
  docs/polish.md line ticked or waived, D29), the story re-review (story gate 120/120) and wrote `tools/release.py`.
  This session: (1) **Full build re-tour** (the polish changed ~1,800 lines, so the visual manifest was stale):
  `warp.py --build --root tour` in 8 foreground batches of ~550k frames (~7 min each, 3 jobs, ~1,300 frames/s,
  286/286 ok) + the 12 stress-card menu scenes; `vqa.py sheets/init/todo/run`: 453 changed or new sheets in 38
  chunks of 12 (~72 s each with claude), 5 flagged, all resolved in `work/qa/verdicts/recheck_s70.tsv`:
  b_11_1/b_12_1 talisman count follows mash timing in the original too (rom/ mash 40 -> 2 left, mash 37 -> 1);
  ren_c_15_2 box caught between lines (dense run fine); c_17_2 **侍 timer badge** = PUPPET/HMK_TE01.VLY, kept as
  art (**D30**, README updated); e_00_h00 save box: the English credits end later than the original's, so the tour
  stops before it; a dense run shows "Save your game.", "Checking...", "Saving..." / "Do not remove the memory
  card.", file select and overwrite prompt in English (`work/qa/shots/phase8/memcard_saving.png`; first in-game
  shot of the memcard_msg group). (2) **Hotfix:** EXE@800109D0 "Checking" -> "Checking..." (matches "Saving...";
  12-byte slot), checked in game, gate waived for that build (`MANIFEST.waive`). (3) Release gates: smoke ok,
  jp_left 0 unintended (debug 108, known 21, tty 195), vqa 863/863, story 120/120, cover 38,325/38,327 (2 waived),
  bincover 0 failing (170 shown, 1,700 waived), boxes 0 problems, polish.md 0 unticked, README ok.
  **Next (owner):** playtest the v1.0 patches, then publish if wanted (`references/pipeline.md` §Publish). Any later
  text change needs a new tour or a waive with an in-game check, and `release.py --force`.
- **Session 69 (phase 8 -> 9):** s51 leftovers closed. (c) **Duel command menu in game:** ATTACK / SPECIAL / ITEM /
  RANGE / FORMATION / RETREAT and the S/M/L popup (`work/qa/shots/phase8/kaku_cmd_menu.png`, run
  `work/qa/warp/kaku_btn2` f11610; route: `kaku` scene, `--var PRESS_AT=0`, 30x "54 -;6 circle", then "84 -;6 cross"
  x2, "84 -;6 down" x2, frames 11600-11700). Down/up switch the acting character, not the menu cursor; the menu shuts
  after ~120 frames, so FORMATION (FORE/REAR), COMBO OK and Low Spirit! were not reached in game: they are rows of the
  same KSSTATE.VLY sheet, checked in a decode of the built data (`gfx.py preview vlz`,
  `work/qa/shots/phase8/data_ksstate.png`). States made by warp freeze in play.py (skill-gotchas line 16): drive
  KAKU by PRESS routes. (b) **ETC.DAT army plates / 0x15C10 STA panel:** ring command 6 is Form (編成); it does
  nothing on turn 1 with `edit_ok.mcd` or `stress_max.mcd`, so the plates stay data-checked
  (`data_etc_10140.png`, `data_etc_15c10.png`; the same block's Info tabs and stat labels are in game since s51).
  (a) **TACT seals in game:** the duel intro cards carry them ("Kukone Army", "Kiyomizu";
  `work/qa/shots/phase8/tact_seals.png`, tour `game_over` f16800). Build unchanged (disc 1 track 1 sha1
  8b0b5db7), check green (75 tests).
  **Resume here (phase 9):** the release done-when (skill table, `references/pipeline.md` §Release): every chapter's
  story-pass verdict still current (`qa_gate.py check work/qa/story/manifest.tsv`; lines changed after phase 6 lose
  theirs), `docs/polish.md` has 125 unticked lines (review Minors: work them or tick with a reason), `tools/release.py`
  runs the gates (vqa, cover, bincover, boxes) and `jp_left`, debug tool off in the release build, xdelta per .bin
  re-applied and verified, README with no template placeholders and the base hashes, zip = patches + README. Never
  `gh release create`.
- **Session 68 (phase 8):** (1) **Bin-string coverage gate:** new `tools/bincover.py starts|report|waive`
  (docs/re/flow.md §Text coverage, Bin strings). `report` exits 0: **170 / 1,870 shown** (probe_strings reads credited
  by the bytes in RAM: marker logs from phase 5 + new normal-build tours under `work/qa/binprobe`: menu_map_store,
  tact, battle_n_move, kaku, zmap2, evmode3), **1,700 waived** in `docs/bin_unshown.tsv` (generated by `waive` from
  docs/bin_groups.tsv: tty/debug never drawn; table/range/hand members of a box whose code drew probed members). Weak
  spot: 15 groups have 0 shown (tact_map/tact_skill in TCCMN are read from copies; spell lists, tact_msg/popup/
  result/confirm, memcard_msg, save_slot, council_help, map_spell*). More debugger tours added nothing (7.5 min per 3
  scenes). Regenerate after a probe tour: `bincover.py report`, then `waive` (it rewrites the file whole).
  (2) **OPENING0 disclaimer: unreachable, kept Japanese** (docs/re/graphics.md §Still to do: 24k-frame idle cold boot
  with attract loop never shows it). Build unchanged (disc 1 track 1 sha1 8b0b5db7), check green (75 tests).
  **Resume here:** the s51 leftovers, all needing a driven battle/map: (a) TACT unit seal screen (NME/NMP seals;
  drive two units into contact in `battle_n_move`, or find their loader in TACT.BIN), (b) ETC.DAT army-name plates
  (0x10140, a roster screen) and the 0x15C10 STA/ATK panel in game, (c) duel command menu shots (ATTACK..RETREAT,
  status cells, COMBO OK, Low Spirit!, FORE/REAR; `kaku` scene + `work/states/kaku.sstate`, play session). Then the
  phase-8 done-when check (vqa.py check, inkbox, stress sheets, cover.py report, bincover.py report) and phase 9.
- **Session 67 (phase 8):** **Choice coverage done:** `cover.py report` **38,325 / 38,327** (event lines + the 500
  choice entries, op 87/C0), 2 waived, 0 failing. The walker (probe_walk.lua) now takes `C <start> <end> <key>`
  targets and logs a choice when the script pointer leaves the op's start; how 87/C0 run and why OMAKE_ runs can't
  stand in for CHR_ ones: docs/re/flow.md §Text coverage, Choices. 3 foreground batches (~7 min each, 2.4-2.7 GB
  free). New probes `probe_opwait.lua` (script pointer changes), `probe_scriptptrs.lua`. Build unchanged (disc 1
  track 1 sha1 8b0b5db7), check green (75 tests).
  **Resume here:** bin strings (EXE/overlay, 1,870 entries): only 133 were ever read by `probe_strings.lua` (the
  rest of docs/bin_groups.tsv is range/table/hand/static inference, `how` column). Plan: a coverage table of bin
  strings keyed by address + first built bytes (overlays share addresses: credit a read only when the logged bytes
  match the normal build's bytes, as `boxes_text.read_logs` does with marker bytes), probe tours with `--debugger
  --jobs 1` (`probe_strings.lua`, STARTS from `boxes_text.py starts`), then waive debug strings (noise.tsv,
  `status: debug`) with reasons. Then the s51 leftovers, the phase-8 done-when, phase 9.
- **Session 66 (phase 8):** **Event-text coverage done:** `cover.py report` 37,825 / 37,827, 2 waived (empty
  strings, docs/text_unshown.tsv), 0 failing. probe_walk `EARLY=n` + `cover.WALK_EARLY` (FIE_C_10, EVENT2 C_14/C_15
  end before their first line; jump on the frame after load); new scenes `b_00_1ev`, `c_00_2ev` (+ c_14/15_2ev) run
  B_/C_ under EVENT.BIN, whose branch holds B_00's villain council and C_00's 72 lines; N0's hanging line reached by
  natural flow (seen_n0 trick), shot ok. Details docs/re/flow.md §Line walker. A pcsx run outlived its frames for
  10 min (EVENT2/N0): kill it, the log is complete. **Resume here:** (d) choices (op 87/C0) and bin strings
  (`probe_strings.lua`, --debugger), then the s51 leftovers, the phase-8 done-when, phase 9.
- **Session 65 (phase 8):** host memory 0.3-2.3 GB free (java/qemu from other work). N0 walks showed why runs
  "walked" with no text: jumping to some lines (N0 675, key AF4B2BC7) hangs the interpreter, and every later jump
  stalls. `probe_walk.lua` now logs `WALKSTUCK <file> <key>` after 3 empty jumps in a row and ends the run;
  `cover.py walk` writes those keys to `work/qa/cover/skip.txt` (SKIP), and `--again` runs a file again into
  `walk_<file>.rN` (docs/re/flow.md §Line walker). EVENT1/N0: run r2 walked to its end (+280 lines; killed for low
  memory before its final shot, log counts). Coverage **36,419 / 37,827**. **Resume here** (foreground, one file a
  call, timeout 600 s, re-check free memory first): loop `cover.py walk --jobs 1 --per-line 20 --again --only
  EVENT1/FIE_C_10` while each run adds text (WALKSTUCK runs end early and add a skip key; stop when a run adds
  nothing), then `cover.py report --list` for the files left, the same `--again` loop on any with many unseen lines,
  then (c)/(d) of Session 61.
- **Session 64 (phase 8):** host memory 0.3 GB free at start (java from other work). New `cover.py walk --only FILE..`
  (one file per run). Foreground walks are fast (~450 frames/s): EVENT2/TANSAKU 29 s, EVENT1/N3 89 s (**N3 walks
  now**, v0.94=1: 189/189 jumps to the end). EVENT1/N1 walked to its end (402 lines, WALKEND f48653) but the run went
  past the 10-min foreground limit, was moved to the background and Claude Code killed it for low memory before the
  final shot; its log counts, dir kept. Coverage **35,441 / 37,827**. FIE_C_10 diagnosis: at v3.1=6 the file loads
  (zmap, kind 2) and hands over to CHR_10 ~300 frames later with no line, so `cover.WALK_POKE` is back to v3.1=4,
  which walks ~20 lines before handing over. **Resume here** (foreground only, one file a call, timeout 600 s):
  `cover.py walk --jobs 1 --per-line 150 --only EVENT1/N0` (~110k frames, ~4-6 min at normal memory); then
  `rm -r work/qa/cover/walk_EVENT1_FIE_C_10` and repeat `cover.py walk --jobs 1 --per-line 20 --redo --only
  EVENT1/FIE_C_10` while each run adds lines (SEEN skips what earlier runs showed, so every run starts past the
  last handover); stop when a run adds none, and waive the rest. Then (c)/(d) of Session 61.
- **Session 63 (phase 8):** host memory still ~0.9 GB free at start (other repos' pytest/gradle/Android qemu).
  Deleted the stale walk_ dirs (FIE_C_10, N3, N0, N1 in EVENT1 and EVENT2). Re-ran EVENT1/FIE_C_10 with
  v3.1=6 (foreground, 1m46): **still 0 jumps** (27 text). The log shows FIE_C_10 loads as a zmap script
  (`kind 2`, interpreter 2) and the walker never jumps in it; v3.1 is not the cause. Next idea: make probe_walk
  drive interpreter 2's script pointer, or waive FIE_C_10's map talk. Then started N0+N1 (`--per-line 150
  --budget 190000`): Claude Code killed it for low memory midway through N0 (675/1084, no final), and that dir
  was deleted. Coverage now **33,945 / 37,827** (the deleted N0/N1/N3 dirs took their lines out; re-running them restores
  ~2k). **Resume here:** the same plan as Session 62, run one file at a time in the foreground with
  `--budget` just above that file's frames (N0 112550, N1 72800, N3 41000, EVENT2 TANSAKU 13150; `cover.py walk
  --dry` shows them), and only with more than ~3 GB free.
- **Session 62 (phase 8):** host memory still low at start (0.8 GB free; java/gradle and an Android qemu from other
  work held it, not ours). Ran the 10 small leftover walks (EVENT2 C_15, N1, REN_C_08..15, TANSAKU) with `--jobs 1`
  in the background: 9 finished, Claude Code killed the run during TANSAKU (0.1 GB free); walk_EVENT2_TANSAKU
  deleted (re-run it), EVENT2_N1 kept (26/26, only the final shot missing). Coverage **35,818 / 37,827**.
  `cover.WALK_POKE` now starts FIE_C_10 at v3.1=6 and N3 at v0.94=1 (untested). **Resume here:** in the
  **foreground** only, when memory allows: delete walk_EVENT1_FIE_C_10, walk_EVENT2_FIE_C_10, walk_EVENT1_N3,
  walk_EVENT2_N3, walk_EVENT1_N0, walk_EVENT2_N0, walk_EVENT1_N1; run `cover.py walk --per-line 85 --jobs 1
  --budget 60000` for TANSAKU + FIE_C_10 + N3 first (check `walks`: N3 must show text > 0; if not, read N3's
  first ops in evevars.py for the other vars v0.60/v0.61/v0.50), then N0/N1 with `--per-line 150`. Then (c)/(d)
  of Session 61 below.
- **Session 61 (phase 8):** **Line walker over every EVE file:** `probe_walk.lua` now takes SEEN (skips shown keys),
  matches heads the warp patched, starts walking a file that never shows a first line; `cover.py seen|walk|walks`
  (docs/re/flow.md §Text coverage, Line walker). 7 batches: **35,623 / 37,827** lines shown (was 4,777). Stopped
  because Claude Code killed batch 7 for low host memory (0.2 GB of 15.5 GB free, with no emulator running: java,
  qemu-system-x86_64 and Memory Compression held the most); run nothing until memory is back.
  **Resume here:** (a) delete any `work/qa/cover/walk_*` dir that `cover.py walks` shows with `NO FINAL`, then
  `cover.py walk --per-line 85 --budget 250000` in the foreground (batches under 10 min; 10 runs / 131k frames
  left, EVENT2 copies); (b) redo the four that need care: N3 (add `"EVENT1/N3": "v0.94=1"` etc. to
  `cover.WALK_POKE`, test first), FIE_C_10 (turn 4 hands over: try 6 or 7), N0 (760/1084: re-run, `--per-line
  150`), N1 (428/459): delete their walk_ dirs and re-run; EVENT2 N0/N1/N3 likewise; (c) `cover.py report --list`,
  waive the rest with reasons in docs/text_unshown.tsv; (d) choices (op 87/C0) and bin strings
  (`probe_strings.lua`, --debugger). Then the s51 leftovers, phase-8 done-when, phase 9.
- **Session 60 (phase 8):** (1) **inkbox done** (shots `work/qa/shots/phase8/inkbox_*.png`): council menu
  plates centred (25/24, 25/24, 5/5, 25/23, 27/26 px). The others are left-aligned by the game itself, matched
  against the original's shot of the same box: op-87 box (chr_04_1 v3.1=14, f11300) left 18 / right 15, original
  18 / 8, top/bottom 7/10 in both; op-C0 plates (chr_10_1 v3.1=4, f11160) left 2-4 like the original's 2-3, plates
  sized to the longest option; map menu 17/6 vs original 17/7; map Yes/No 17/12 vs 17/7 (cursor column, minimum
  frame width). (2) **Text coverage started:** `tools/cover.py` + `tools/lua/probe_cover.lua` (no debugger; docs/re/
  flow.md §Text coverage). All 282 scenes with the probe (`--root cover`, 9 batches of <=500k frames, ~6 min
  each, list `work/qa/cover_batches.txt`): **4,777 / 37,827** event lines shown; per file `cover.py files`.
  (3) **Line walker works** (`tools/lua/probe_walk.lua`, targets `cover.py targets` -> work/qa/cover/targets.txt,
  182 built EVEs, every file's `85 1F lo hi 00` count = its lines): DWELL 8 frames after each new line it sets the
  script pointer to the next op-85 whose key is unseen; boxes keep drawing (`work/qa/cover/walk_chr04`, f19800).
  Test: chr_04_1, 20000 frames: 123 new lines, ~80 frames a line, reached 125/179. The file is matched by a hash
  of its first 64 bytes, then re-checked every 30 frames until all targets are in RAM (the head loads first).
  **Resume here:** (a) add a SEEN file to probe_walk (keys already shown in work/qa/cover/**/log.txt, written by a
  new `cover.py seen`) so a run walks only unseen lines; (b) one walker run per EVE file with unseen lines, using a
  scene of that file (scenes.tsv eve column; ZMAP1 runs under interpreter 2, scene zmap1_0) with frames = 10000 +
  90 * unseen lines (`--root cover --as walk_<file>`, batches under 10 min); EVENT2 copies share most keys with
  EVENT1. Command: `warp.py SCENE --build --root cover --as walk_X --probe tools/lua/probe_walk.lua --var
  "TARGETS='<abs path>/work/qa/cover/targets.txt'" --frames N`. (c) `cover.py report --list`, waive the rest with
  reasons in docs/text_unshown.tsv; (d) choices (op 87/C0, 500, not in the line buffers) and bin strings
  (`probe_strings.lua`, --debugger). Then (4) the s51 leftovers, phase-8 done-when, phase 9.
- **Session 59 (phase 8):** **Opening movie credits in English** (`tools/fmv.py`, `gfx/fmv.tsv`, docs/re/graphics.md
  §Opening movie credits): all 8 cards of `MOVIE/HMM_20.STR` (V1-V4 drifting vertical cards, H1-H4 blocks)
  inpainted and re-lettered, 470 frames re-encoded by jPSXdec, held by `fmv.verify` in `build.verify_bins`, cached
  in `work/fmv/cache/` (Java/jPSXdec/OpenCV only needed when the tsv, script or fonts change; `pip install
  opencv-python-headless`). New test `tests/test_fmv.py`. title + omake_0 re-toured and reviewed ok; H1-H4 (past
  the tour's end) shot in game, `work/qa/shots/phase8/fmv_credits.png`, review agent ok after fixes (leftover
  ー strokes, logo-mark bleed, H1 label on bright leaves, H2 near the right edge). Gate `vqa.py check`: 859 sheets,
  **0 not ok**. Check green (75 tests), smoke ok, build disc 1 track 1 sha1 8b0b5db7.
  **Resume here:** the rest of the Session 56+ Resume list below: (2) inkbox on choice boxes, (3) text coverage,
  (4) the s51 leftovers. Then the phase-8 done-when (stress saves' menu sheets, textcover.py) and phase 9.
- **Session 58 (phase 8):** (1) **Staff-roll glow fixed:** the per-line glow is a type byte in STAFF.BIN's line
  table (0 name, 1 section, 2 heading, 3 company) picking a strip of `STAFF_BG.DVE`; `gfx.glow_patch` widens the
  green and yellow strips to x 6-185 (docs/re/graphics.md §Credits, Glows). e_00_h03/h04 re-toured, 14/14 ok.
  Shot `work/qa/shots/phase8/staff_glow.png`. Check green (72 tests).
  (2) **Opening FMV credits (the last 2 gate issues, title/vqa + omake_0/vqa): researched, not fixed.** They are in
  `MOVIE/HMM_20.STR` (disc 1 only); cards, frame ranges, English, the verified jPSXdec export/replace commands and
  the plan are in docs/re/graphics.md §Opening movie credits. jPSXdec v2.0 is unpacked in `tools/jpsxdec/`
  (gitignored), Java 17 in `~/.jdks/`. (Done in session 59.)
- **Session 57 (phase 8):** (1) **Duel intro 対 -> "VS"** (gfx group `versus`): a raw 48x48 4-bit image in
  TCCMN.LZD (docs/re/graphics.md §Duel intro 対), redrawn by `gfx.versus_patch` over the text build's TCCMN,
  span allowed in `build.verify_bins`, tested in test_gfx. Shot `work/qa/shots/phase8/duel_versus.png`. New probe
  `tools/lua/probe_vram.lua` (VRAM + RAM dumps at frames). game_over, game_over_3/4, battle_e_kaku re-toured and
  reviewed: all ok (2 flags on "focus attack" were a unit's weapon crossing the box: `verdicts/recheck_3.tsv`).
  (2) **Staff band, not solved:** STAFF.BIN loads at 0x800911B0; STAFF.CHM is in RAM at 0x80168FF0 during the roll
  (staff1 f23000, build). No u16 slot run in RAM either (a 300..330 u16 run at 0x8005EB16 is an EXE table, not the
  roll); a pointer list at 0x80158124.. holds slot-table addresses (slots 0, 267-274, 291-310, 320) between other
  heap pointers, likely allocator bookkeeping. Next: `--debugger` read watch on the slot table entries 0x80168FF0 +
  4*315 / 4*323 (`probe_watch.lua`) around staff1 f22900-23000 to find the line reader, then its glow decision.
  Gate `vqa.py check`: **5 not ok** (e_00_h03/vqa_16, e_00_h04/vqa_10,11 staff band; omake_0/vqa, title/vqa: FMV
  credits). Check green (72 tests), smoke ok.
- **Session 56 (phase 8):** (1) **Save title fixed (D27):** the 会議/城 in menu_save came from an original-game
  card. An English-build save showed the real bugs: the BIOS card title (EXE 0x800271DC, SJIS only) came out
  garbled ASCII, and castle-name mode words ("Hisakajima Castle") overran the 20-cell slot line. Title strings back
  to Japanese, mode word left out of it, old `run_order` patch removed (that code is the card title, not the list),
  slot line `%-10s .. C%02d` with the list copy widened to 21, the save-only castle table drops "Castle". English QA
  cards `work/saves/{base_n0,edit_ok,stress_max}_en.mcd`; menu_save re-toured (tour, tour/stress) with them and
  reviewed ok. Gate `vqa.py check`: **13 not ok** (7 red 対: game_over/vqa_4,6,7, game_over_3/vqa_6,7,
  game_over_4/vqa_4,6,7; 3 staff band: e_00_h03/vqa_16, e_00_h04/vqa_10,11; omake_0 + title FMV credits).
  Check green (72 tests), smoke ok. Next: the Resume list below, minus the save title.
- **Session 55 (phase 8):** (1) Re-toured the s54 fixes (c_14_2, c_15_2, evmode3, fie_c_02/04/05_2): all ok.
  (2) **"Kutan" fixed:** ZMAP name records carry a plate size byte (docs/re/engine.md §Name plates), still the kanji
  count; `insert.zmap_plates` (called in `build.patches`, spans in `build.ASM_RANGES`, test in test_insert) sets it
  from the English. menu_map_train, battle_skill, fie_c_04_2, menu_map_ring re-toured: ok. (3) Not bugs, in
  `work/qa/verdicts/recheck_2.tsv`: c_22_2 (1 px glyph bearing), menu_map_turn (the advisor line shows at f5040
  and the route dismisses it: `work/qa/shots/phase8/turn_advisor.png`), game_over/vqa_9 (滅 watermark kept, D26).
  (4) **Staff-roll yellow band** (company headings): a fixed glow at x 196-235 in both builds; the original gives
  long company names (無錫馬良動画有限公司 slot 270, 東京アニメーションセンター 294) **no** glow. Fix to do: drop the
  glow for English company lines wider than the band (Group TAC Digital Lab 315/355, Takahashi Production T2 Studio
  323/362, Music Production Support, Concept, Original Story & Scenario). The per-line glow flag is not found yet:
  STAFF.BIN holds no u16 slot list (searched slot, slot-29/-30); next, watch the CHM slot reads or the glow
  sprite's caller under `--debugger` on e_00_h03 (~f42900). Gate `vqa.py check`: **14 not ok** (8 red 対, 3 staff
  band, menu_save title, omake_0 + title FMV credits). Check green (72 tests), smoke ok.
- **Session 54 (phase 8):** (1) **Heart Mirror title plate** found: `PUPPET/HMK_SIN.VLY` (plate at 48..120, 208..224
  of the 672x232 sheet, beside the arrow buttons), row in `gfx/vlz.tsv`. Style a/t/b grew the file by ~212 bytes and
  `verify_vlz` refuses growth; style h (pixel caps "HEART MIRROR") encodes 76 bytes smaller. (2) ZMAP@80093870
  敵部隊数 "Enemy Units" -> "Enemies" (fits the 8-cell plate; fixes fie_c_0*/zmap3). (3) Rebellion map cards
  (乱 kept as art): EVCG 228 重丘城 "Shigeoka", 249 貴千穂城 "Takachiho" (style w), new scenes `evcg_228`/`evcg_249`
  (mkscenes). (4) Re-toured those scenes, strip_163/180 and stress menu_kokoro; review agent: 12/12 ok. Gate
  `vqa.py check`: 854 sheets, 0 without a verdict, **26 not ok**. Check green (71 tests), smoke ok.
  **The red 対 (duel intro card, game_over*)**: not in TCCMN (no TIMs), KAKU.BIN/TACT.BIN (no TIM/VLZ), KSEFF,
  KSMG, ZMAP ETC, nor the graphics survey. Next lead: `probe_cdlog.lua` under `--debugger` on `game_over` (which
  file loads just before the 対 card, ~row 3 of vqa_4), or a VRAM dump at that frame; KAKU/*.UPL are polygon
  lists, KP006.UPL unchecked.
- **Session 53 (phase 8):** (1) **Tours done** in the foreground at `--jobs 3`, in batches that each finish inside
  the 10-minute tool limit (40 build scenes ~7 min; background runs get killed for low host memory): `tour_jp`
  280/280, `tour` 280/280, both stress dirs 12/12. (2) **Visual QA round 1**: 852 sheets in 71 chunks of 12
  (`vqa.py run` 15-18 chunks per call at `--jobs 3`, ~6 min), 103 issues, 8 sheets with no verdict (evcg_142/143/
  230/231/238/239/240, strip_180: rerun them). Issue list: `work/qa/issues1.txt`. (3) **Fixed: extra English boxes
  typed on in the same box.** 1230 lines split a box with a mid-line `{wait}` (D13), but 0x15 alone waits without
  clearing; `insert.paged` writes 0x15 0x0C (verified in game, E_00@0013B). This also fixes the mid-word wraps
  (e_00_h00, e_00_r5, fie_c_03_2, tansaku, tact_tut_*). (4) **Fixed: map command ring labels cut to 4 cells**
  ("Atta", "Scou", "Invi"): `text.asm` widens the ring's clip window 24 -> 48 px, its plate to 4 middle pieces, the
  scroll gap/step, and shifts it 12 px left; ZMAP.json centres the 10 labels with leading spaces; boxes.tsv
  ring_cmd 8. Shot `work/qa/shots/phase8/ring_attack.png`. (5) Save list heading centred (7 leading spaces, the
  original has 6 before 22 cells).
  **Not bugs** (write them as ok in a recheck file with these reasons): omake_1/2 black tile (the English menu
  shows at f9690, timing only: `work/qa/warp/omake1_dense`); "Ninja Suord" (reads "Sword" at full size, a downscale
  misread); speaker plate on chr_05_2, chr_13_2, ren_c_05_1, e_00_h06 (the next line's plate goes up for a few
  frames while the last box is still shown: `work/qa/warp/c5dense` f12160-12200); "R-right." on black (fade).
- **Session 52 (phase 8):** (1) **Council menu art English (D25)** in `gfx/vlz.tsv`: PUPPET HMK_NAI (menu plates
  Equip/Gifts/Heart Mirror/Info/Save/End, money plate 枚 dropped, date plate 年/月 -> "／", 週 dropped), HMK_EQP
  (Remove, Equip tab, ATK/DEF/AGI cells, Attack/Defense/Agility), HMK_PREZ (Gifts), and EVENT.BIN's money plate
  0x28468 rewritten **in place** inside the overlay (`gfx.VLZ_EMBED`, romdiff span `gfx.vlz_spans`, checked in
  `build.verify_bins` and `tests/test_gfx.py`). Not yet seen in game (the tour below will show the council).
  (2) **Tour tooling:** `warp.py --root DIR` (output under work/qa/DIR); `tools/vqa.py sheets|init|todo|run|check`
  (sheets = full-size frames after the warp, repeats dropped, each paired build | original from `tour_jp`; manifest
  `work/qa/manifest.tsv` with `--build build/build.sha1`, which build.py now writes for all tracks; `run` sends a
  chunk to the review agent with `docs/visual-qa-brief.md` and writes `work/qa/verdicts/<chunk>.tsv`). Stress card
  `work/saves/stress_max.mcd` (recipe in vqa.py's docstring: money 9999, every store item and gift 99).
  (3) A 6-job tour was killed by Claude Code for low host memory (the build tour had finished 280/280 on the
  previous build, then deleted for the re-run); the 3-job re-run was killed too, after 161/280 tour_jp scenes
  (BLOCKING under Waiting on the user). The chain to run: `warp.py --all --root tour_jp --jobs 3` (or only the
  scenes missing from work/qa/tour_jp), `warp.py --all --build --root tour --jobs 3`, then for the stress card
  `warp.py menu_equip menu_gift menu_kokoro menu_save menu_end menu_gift_list menu_map menu_map_items
  menu_map_save menu_map_info menu_map_store menu_map_ring --sav work/saves/stress_max.mcd --root tour_jp/stress`
  and the same with `--build --root tour/stress`.
  (6) **Recheck round** (issue scenes re-run on the fixed build, 14 chunks): 103 -> 48 not ok; the non-bugs above
  are written as ok in `work/qa/verdicts/recheck_1.tsv`, so 33 remain (`work/qa/issues2.txt`). Strip plates
  reworded after it (gfx/cards.tsv, preview checked, not yet re-toured): 163 "Kyushu Occupiers" (was "Occupation
  Army"), 180 "Next day, / the Kukone army / found Tenmoku / gone.".
- **Resume here (phase 8, session 56+):** done in s54/s55: strip_163/180, Heart Mirror title, 重丘城, "Enemy
  Units", "Kutan" plate, c_22_2 / menu_map_turn / 滅 (not bugs or D26). Left: the 14 in Session 55 (4); the
  items below that name them are the open ones. (1) Re-run anything fixed next (`warp.py
  <scenes> --build --root tour --jobs 3`, batches that end within 10 min: the e_00_* endings are 48000 frames),
  `vqa.py sheets <scenes>`, `vqa.py init`, `vqa.py todo`, `vqa.py run <new chunks>`, then `vqa.py check` until it
  exits 0. Open issues still to fix: **save title** 会議 / 城 in the save list (stress card; make a save in the
  English build and check, status Session 27 notes), c_22_2/vqa_2 (Higashiyama box lines 2-3 look 6 px left of line
  1: zoom in), **art** still Japanese: the red 対 on the KAKU duel intro card (battle_e_kaku,
  game_over*), the Heart Mirror screen title 心鏡 (menu_kokoro, evmode3), 重丘城 castle label on the 乱 rebellion map
  card (c_14_2, c_15_2), strip_163 plate shows "Occupation Army" without "Kyushu" and a squeezed "Moonshadow
  General" plate, "Enemy Units" plate too tight on the Kunimi castle panel (fie_c_0*, zmap3), staff-roll heading
  colour band narrower than long English headings (e_00_h03/h04), faint 滅 behind game-over card 1 (game_over/vqa_9,
  probably art: decide and note). **FMV**: the opening movie (title, omake_0 movie) has burned-in Japanese staff
  credits (原作/シナリオ 舞阪洸 ..., MOVIE/*.STR): per D3/ the one-shot answers, translate with jPSXdec
  `-replaceframes` (references/platform-ps1.md). **Other**: portrait name label shows "Kutan" on some frames
  (menu_map_train, battle_skill; not the ring's clip: find its drawer); menu_map_turn: the English never shows
  Takatora's 会議のお時間です on the map (check with dense shots); kaku debug menu's 振動 lines (debug only: waive);
  load2 council menu caught mid-animation (recheck). (2) inkbox on choice boxes (op 87
  CHR_04 horse race, op C0 plates CHR_10, map はい/いいえ menu_map_turn) and the centred council/map menus.
  (3) Text coverage (not started): 37.8k of 41.4k strings are event lines; plan: `probe_strings.lua` already logs
  TEXT for bin strings under `--debugger`; event lines need the reader hook (`probe_text.lua`, 0x8002D3D0) to log
  `TEXT <id>`; scenes run to their script ends with mash; waive what no scene can reach with reasons. (4) Still
  open from s51: ETC.DAT army plates / 0x15C10 panel in game, duel command menu shots, TACT seal screen, OPENING0
  disclaimer reachability.
- **Session 51 (phase 8):** (1) **Game-over cards all in game:** scenes `game_over_2`..`_5` (mkscenes: the
  `game_over` route + held poke `!0x80086048=N`; OPENING 0x80094448 picks GAMEOVER.DAT entry halfword
  0x80086048 - 1), shots `work/qa/shots/phase8/gameover_2..5.png` (f29000). (2) **ZMAP/ETC.DAT map UI (D24)** in
  `gfx/vlz.tsv`: 0x10140 army plates, Army/Captain/Sorcery/Soldier Info tabs, stat labels (style a: the inpainted
  style w grew the block 23248 -> 26660 and the build refuses a larger ETC.DAT; a = 20964); 0x15C10 STA/ATK/DEF/AGI;
  0x3060 date "1 / 4 / 1" and talisman "[icon] 0" (new style h = m with the ground voted from mid-tone colours only;
  PIX glyph "／" for a slash, since "/" splits lines; empty en clears the rect). In game (build a421863..):
  `map_info_captain.png`, `map_info_sorcery.png`, `map_info_army.png`, `map_hud_date.png`. Not yet seen in game:
  the army-name plates (九峪軍団.., a roster screen) and the 0x15C10 STA/ATK panel. (3) **Open bug 1 narrowed**
  (below). Check green (70 tests), smoke ok.
- **(s52: item 3 PUPPET/EVENT.BIN done; rest carried above) was: Resume here (phase 8, session 52+):** (1) find the screens that show ETC.DAT's army plates and the 0x15C10
  panel (体攻防俊 + 民 meter; 民 kept as an icon row), shoot them. (2) Duel command menu shots (s50 item 1: ATTACK..
  RETREAT, status cells, COMBO OK, Low Spirit!, FORE/REAR). (3) PUPPET HMK_EQP/NAI/PREZ, EVENT.BIN 枚 (in place;
  drop it or match D24). (4) TACT seal screen, then the phase-8 list (screen tour + visual QA via review_agent.py,
  inkbox, stress saves, textcover). N0 council QA is no longer blocked (bug 1 only affects `--debugger` runs).
- **Session 50 (phase 8):** **open bug 3 fixed.** The VLZ header word 0x3C (VLZ2 and VLZ3) points at a `UAD\0`
  table the decoder never reads but KAKU does: the sprite rects (u, v, w, h, anchor; 32-byte entries, length =
  BE u16 at +10) it cuts the HUD from the sheet with. `vlzenc.encode` dropped it (and 0x3C kept a stale offset past
  the shrunk file), so the whole HUD vanished. The encoder now copies UAD and STP in the originals' order (header,
  CLUT, streams, UAD, STP) with every section 4-aligned (`vlzenc.uad`, `docs/re/graphics.md` §VLZ format, test in
  `tests/test_vlz.py`). Untouched re-encodes grow by 4 bytes (188 of 770 blocks; 12 on one), relettered ones
  shrink. The parked rows are live (`gfx/vlz_pending.tsv` removed); clear0 stays off (not needed). In game:
  `work/qa/shots/phase8/kaku_hud.png` (warp `game_over --build --frames 27400 --as kaku_s50c`, f27200; f27400
  shows LOSSES / DEFEAT). Row tags まえ/うしろ sized from the UAD (two 16x8 sprites at 64,128 / 80,128): FORE /
  REAR (style m; m's border ground now skips the ink colour, else REAR came out a white block). FORE/REAR and the
  command menu / status popups are not yet seen in game (need a duel where the player picks commands).
  Scene `kaku` (debug setup menu -> battle) with `--build --state --mash 60` ends on the command menu: ATTACK /
  FORMATION tab, S/M/L button icons in the special list, combo 10, shield/sword icons all English
  (`work/qa/shots/phase8/kaku_cmd.png`, run `kaku_s50m`, state `work/states/kaku.sstate`, play session
  `work/play/kaku50`: one `down` did not move the tab; the menu's buttons are still unknown).
  Check green (70 tests), smoke ok on the 9b8f797 build.
- **Resume here (phase 8, session 51+):** (1) shots of the duel command menu (ATTACK..RETREAT), the status cells,
  COMBO OK, Low Spirit!, FORE/REAR: drive a duel with input (the `game_over` warp idles; find a warp or route
  where the player commands a duel). (2) Game-over cards: shots of the other 4 reasons. (3) Rest of VLZ:
  ZMAP/ETC.DAT map UI, PUPPET HMK_EQP/NAI/PREZ, EVENT.BIN 枚 (in place). The UAD table also gives sprite sizes for
  every other VLZ sheet: use it to size labels. (4) TACT seal screen, then the rest of the phase-8 list (screen
  tour + visual QA via review_agent.py, inkbox, stress saves, textcover). Open bug 1 still blocks N0 council QA.
- **Session 49 (phase 8):** KAKU duel HUD art English in data (D23, glossary): KSSTATE (気 tab SP, コンボ可
  COMBO OK, 小中大 S/M/L twice, 防/攻 shield/sword icons at the stance bar, 9 status cells FAST/SLOW/SP+/SP-/
  ATK+/ATK-/DEF+/DEF-/SEAL, 気力不足！ Low Spirit!, 斬 SLASH, red 〇..九 -> 0..9, command menu ATTACK..RETREAT),
  KSSTATE2's 9 glowing status kanji (same set), KSP000 spell labels (遅早元疲禁攻防). `tools/gfx.py`: style m (own
  3x5 pixel font `PIX`, ground from the rect's border, `[`/`]` = shield/sword icons), style a (b with the border
  ground), and VLZ rendering with `clear0` (index 0 is see-through in KAKU: a cleared rect on it is lettered over
  black and stays index 0; index 0 is never the ink). Left Japanese in KSSTATE: まえ/うしろ (row tags at
  64..94,127..133, ~10 + 21 px: needs the KAKU sprite rects or an in-game sighting to size "FRONT"/"BACK").
  Polish: combo numerals 0 and 4 took an orange highlight (others red); KSSTATE2 status glow colours flattened to
  white. **Parked, not in the build (open bug 3):** a build with these rows (and `clear0=True`) lost the whole duel
  HUD in game (`warp.py game_over --build --frames 27400 --shot-every 200 --as kaku_s49`: f26400+ no panels, SP,
  bars; f27200 an opaque blue-grey block = index 0's CLUT colour 0x4188 drawn solid), where the s48 build (KSSTATE2
  plates only) drew it (`go_dense` f27200). All three files shrank (KSSTATE 23864 -> 17755, KSSTATE2 22594 ->
  17694, KSP000 8848 -> 6042), so not a buffer overflow. The rows are in `gfx/vlz_pending.tsv` (whole vlz.tsv with
  them; the build reads only `gfx/vlz.tsv`), and `vlz_render` passes `clear0=False`: the build is back to s48's
  bytes (KSSTATE2 22594). build/ was built WITH the parked rows: rebuild before any warp.
- **Session 49's resume (item 1 done in session 50):** (1) open bug 3: find why KAKU drops the HUD. Leads: index 0 is not
  see-through by CLUT (KSSTATE's u16 0x18 != 0, clut[0] = 0x4188), so transparency must come from the VLZ3 STP data
  `vlz_image` leaves out, or from how KAKU uploads the sheet (its own copy of the decoder? a fixed packed size or
  block count read from the header?); add one sheet at a time (KSP000 first, smallest; then KSSTATE without
  clear0; then clear0) and warp `game_over --build --frames 27400` after each; compare VRAM with a `ppudump`-style
  probe if needed. Then size まえ/うしろ, take `work/qa/shots/phase8/kaku_hud.png` (f27000 crop 0,150,320,90 zoom 3) and shots of the command menu / status popups. (2)-(4) as in session
  48's Resume below (game-over cards, rest of VLZ: ZMAP/ETC.DAT, PUPPET, EVENT.BIN 枚; TACT seal screen; tour).
- **Session 47 (phase 8):** **VLZ encoder** `tools/vlzenc.py` (format read from EXE 0x8001B330: `docs/re/graphics.md`
  §VLZ format; Python decoder matches the EXE; all 770 disc-1 VLZ blocks re-encode to the same pixels/CLUT, never
  larger, same history length; `tests/test_vlz.py`). Group `vlz` in `tools/gfx.py` (`gfx/vlz.tsv`: file, hex offset +
  cards columns; packs rebuilt by `vlz_pack`, checked by `verify_vlz` in `gfx.py check` and `build.verify_bins`;
  `render_card_image` split so `render_card_pixels` serves any decoded image). Done in data: the 5 game-over cards
  (GAMEOVER.DAT; new style g) and KSSTATE2 plates DRAW / TIME UP / VICTORY / DEFEAT / LOSSES / ESCAPE (style b; new
  style e for 消耗率). In game: `work/qa/shots/phase8/gameover_1.png` (warp `game_over --build --frames 28800`,
  f28800, disc 2). `build.stage` now fills sectors a shrunk file frees with a dummy (they were raw zero sectors).
  All 3 discs built, check green (69 tests; the log shows "Windows fatal exception: access violation" lines from
  unicorn during tests, which still pass). Readings to confirm: game-over names Kaisei (回青), Jakatsu (蛇渇).
- **Session 48 (phase 8):** **open bug 2 fixed** (staff1 hang): the extractor had taken EXE words pointing into the
  overlay area for TACT text refs; one was the overlay table's STAFF entry word 0x800529C4 (= 0x800911E8, inside
  TACT@800911D4), so relocating the "string" TACT@800911E8 repointed STAFF's entry to 0x800923B7 and the CPU ran
  garbage (disc 3 too, but its staff3 warp worked by luck of the bytes there). Found with `tools/lua/probe_trace.lua`
  (new: first hits of a PC list, `--var 'PCS="ADDR,.."'`). `extract.EXE_NOT_REFS` drops the 8 table entry words and
  the load base; TACT.json lost its 6 `exe:` refs and the bogus entry; `test_no_exe_ref_into_overlay_table`. The
  overlay table is now identical to the original on all 3 discs. `warp.py --cue` (new) boots any experiment image
  (a padded original data track ran the roll fine: the CD-DA track shift was not the cause). Credits English in game:
  `work/qa/shots/phase8/credits_1.png`, `credits_2.png`, `credits_end.png` (staff1 f16200/f27900/f29100; roll
  ~f10500-29100, then the clear-save screen). Disc 3 too: `credits_disc3.png` (staff3 f28500, slot 437 line).
  `game_over --shot-every 20` (run `go_dense`) shows no KSSTATE2 plate at f27200-27600: f27400 is KSSTATE (防/気
  still Japanese, item 3), then black; the result plate may not show in this run (try a duel won/lost by time).
  All 3 discs built, check green (70 tests), smoke ok.
- **Resume here (phase 8, session 49+):** (1) done s48 (credits both discs). (2) Shots of the other game-over cards (4 more reasons: the run that loses by time, or poke the
  card index) and of KSSTATE2 (the duel result falls between shots at f27360-27420 of `game_over`: re-run with
  `--shot-every 10`, or `--as`). (3) Rest of VLZ (graphics.md §Still to do): KSSTATE (気 防 攻 中, コンボ可, status
  kanji), KSSTATE2's 9 glowing status kanji (速遅元疲鋭鈍硬軟封: decide abbreviations; same set in KSSTATE), KSP000,
  ZMAP/ETC.DAT map UI, PUPPET HMK_EQP/NAI/PREZ, EVENT.BIN 枚 (in place). (4) TACT seal screen, then the rest of the
  phase-8 list (screen tour + visual QA via review_agent.py, inkbox, stress saves, textcover).
- **Session 46 (phase 8):** EVCG 180 found (N3 0x1723, disc 3: card 523 + `9A` + four `9B` columns; new card style
  q = b turned vertical, white on a flat dark ground): "Next day, / Tenmoku was gone / from the Kukone / army." in
  game `work/qa/shots/phase8/strip_180.png` (scene `strip_180`). 225 is Himiko's portrait, no text (kept).
  **Credits (item 2) done in data:** STAFF.CHM is a u32 offset table (443 slots), not a CHM (`docs/re/graphics.md`
  §Credits); group `staff` (`gfx/staff.tsv`, 413 plates + the 完 card "The End"; `gfx.staff_build`,
  `verify_staff` in `gfx.verify`, test `test_staff_build` discs 1/3; `tools/staff_dump.py SLOT..`). PT Sans Bold 11
  (12 grew the archive by 4 KB; it must not grow). Readings to confirm: `docs/polish.md` §Credits. TACT unit seals:
  still no screen found (tutorial menu/defeat runs and the default `tact` battle run 40k frames: no engagement,
  no seal; TCFILE.DAT names only HMS*.TIM, nothing names NME/NMP: find their loader in TACT.BIN or drive two
  units into contact). Check green (66 tests).
- **Session 45 (phase 8):** story scrolls 87 and 167 found (op `9E 08` / `9E 07`, task 21, hex literals 0x57/0xA7;
  pan rightward, right end first: `docs/re/graphics.md` §Story scrolls): `gfx.render_card_image` takes 4-bit cards,
  new card style s (word-wrapped paragraph boxes, right to left); English in game `scroll_87.png`, `scroll_167.png`
  (scenes `scroll_87`/`scroll_167`). Location strips 222-224/226/227/251/253 and boss plates 41/101/103/129/159/161/
  163/174/176 (op 9A load + 9B per column; each uses its background card's CLUT): style u (o turned vertical), one
  row per column; all 16 in game `work/qa/shots/phase8/strips.png` (scenes `strip_N`, drawn at test positions over
  their own background card). 163's tiny column is a polish line. All 3 discs built, check green (64 tests).
- **(credits shot blocked by open bug 2) was: Resume here (phase 8, session 47+):** credits in-game shot (not taken in s46: the run was stopped by the host
  for low memory before its first frame): `build.py` all discs first (build/ disc 1 predates the "The End" card),
  then `warp.py staff1 --build --frames 60000 --shot-every 300` (the roll starts near f10500), zoomed shots into
  `work/qa/shots/phase8/credits_*.png`, and staff3 on disc 3 (slot 437); VLZ (item 4: write the VLZ encoder,
  decoder EXE 0x8001B330, test by unicorn round trip like `dve.py`; OPENING 18 incl. prologue cards + game over,
  KAKU 16 incl. KSSTATE2 消耗率/敗北, PUPPET 13, ZMAP 4, EVENT.BIN 1); the TACT seal screen; then the rest of the
  phase-8 list (screen tour + visual QA sheets via review_agent.py, inkbox, stress saves, textcover).
- **(done s46 but the seal shot) was: Resume here (phase 8, session 46+):** EVCG 180 (88x112, 翌日 / 狗根国軍から / 天目の姿が / 消えた, tiles stored
  out of order: find its 9A/9B or loader caller and how the tiles are laid out) and 225 (320x239: look at it first);
  find the TACT screen that shows a unit seal and shoot it; then STAFF.CHM credits (item 2), VLZ (item 4), then the
  rest of the phase-8 list (screen tour + visual QA sheets via review_agent.py, inkbox, stress saves, textcover).
- **Session 44 (phase 8):** omake event-art menus 649-663 English (15 x 12 title plates + Event Art / Portraits /
  Back; D22), in game `work/qa/shots/phase8/evcg_649.png`, `evcg_653.png`, `evcg_660.png`; style n erases with
  grow 2 (a ghost of 夏 stayed). 239: plate tops erased (kana tops above y 16 were left), coloured 一二三 -> coloured
  1 2 3 (new style c), in game `evcg_239.png`. TACTDATA done (item 3): group `seals` (`gfx/seals.tsv`, 119 seals +
  VICTORY/DEFEAT/ESCAPE banners, `gfx.verify_tim_lzd` in `build.verify_bins` and `gfx.py check`, 2 tests); DEFEAT in
  game (`tact_defeat.png`, tact_tut_defeat f23700); seals preview only (`seals_preview.png`). **142 is not the duel
  loss** (that is KAKU KSSTATE2 消耗率/敗北, VLZ): it is a minigame sheet; story cards 87/167/180 are not named by
  any literal either: both need a probe of EVENT's EVCG loader (`docs/re/graphics.md` §142). Disc 1 built, check
  green (65 tests); discs 2/3 not rebuilt this session (same archives: run `build.py` before a disc-2/3 warp).
- **(done s45 but 180, seal shot, STAFF, VLZ) was: Resume here (phase 8, session 45+):** find the screen that shows a unit seal (TACT: Info panel, unit select or
  battle start; shot it); probe `0x800B36AC` for 142 / 87 / 167 / 180 (graphics.md §142), then lay out 87 (400x240)
  and 167 (640x240) once their scroll direction is known (4-bit: extend render_card_image to mode 0); vertical titles
  222-227/251/253, boss plates; then STAFF.CHM credits (item 2; `omake_0` plays the staff sequence with vertical
  Japanese titles), VLZ (item 4: KSSTATE2 消耗率/敗北 shows in `game_over` f27360+), then the rest of the phase-8 list.
- **Session 43 (phase 8, cards in game):** scene `evcg_N` (OMAKE_B with its card op patched, `docs/re/graphics.md`)
  shows any EVCG entry full screen: in game and zoomed into `work/qa/shots/phase8/`: 143 (`evcg_143.png`), 230,
  231, 240, 665-667 (`evcg_N.png`), 646-648 (`disc_swap_N.png`), 238. New card styles n / v (black ink on wood,
  v turned vertical): omake menu 238 (Music / Event Art / Movies / Extras, glossary) and 239 (plate sprites + the
  numeral cells as digits). `warp.lua` now applies `s0x` script patches to ZMAP-run scripts too (`spokes`), but
  calling ZMAP1's tutorial sections from a warp stalls the emulator. All 3 discs built (disc 1 again after 238/239),
  check green (63 tests). **Not done:** 142 (YOU WON / 負け is a KAKU sprite sheet): the `game_over` run on the
  disc-2 build passes the duel loss between shots: the duel still runs at f26640 and the 滅 screen is up by f27300,
  so rerun `warp.py game_over --build --frames 27400 --shot-every 30 --as game_over_dense` and look at f26700-27300. 239's coloured 一二三 marks (blue/green/red, x 160-180, y 64-112)
  still Japanese. The game-over screen (滅 / 耶麻台国復興の夢はついえた, f27000+) is OPENING VLZ (item 4 below).
- **Resume here (phase 8, session 44+):** 142 shot (above); omake event-picture menus 649-663 (15 x 320x248, three
  header plates イベント絵 / 顔絵 / 前のメニュー = Event Art / Portraits / Back, then 2 x 6 title plates, style n;
  transcriptions in `docs/re/graphics_text.tsv` rows 66-80 have gaps: read the zoomed dumps, `evcg_dump.py 649`);
  239's coloured marks; then story cards 87/167 (4-bit), 180, vertical titles 222-227/251/253 (seen as small
  vertical captions in `omake_0`), boss plates; then STAFF.CHM, TACTDATA, VLZ.
- **Session 42 (phase 8, cards):** new card styles in `tools/gfx.py` (documented at `cards_rows`): p (paste: move
  original pixels, e.g. the coloured DISC digit), b (bright plate, cleared to its own ground), r (red/green brush on
  dark art, never blue, with its black outline), o (white with thick black outline), i (in-game menu text in a
  screenshot), x (pale ink over a flame, dark rim). Drawn (preview only, **not yet seen in game**): 646-648 "Please
  insert DISC n", 142 YOU LOST, 665-667 army cards (Unit Captain / First..Third Army / Leader / names), 230/231
  battle-HUD tutorial (Kutani, Info/Item/Move/Cast/Flee as in TACT, Orders, Battle Map, Getting Ready, Ready!).
  Previews `work/qa/shots/phase8/*_preview.png`; `tools/evcg_dump.py IDX..` dumps original entries. Warp
  `zmap1_0 --build --frames 40000 --mash 40` did not reach the army cards (stops in a dialogue near f19000): find
  the ZMAP1 offset of `89 99 02` (665) and warp/poke nearer. Disc 1 builds, smoke ok, check green (63 tests).
- **(done s43 but 142) was: Resume here (phase 8, session 43+):** in-game shots of 646-648/142/665-667/230/231 (zoomed, into
  `work/qa/shots/phase8/`); then the rest of the cards list below (omake menus 238/239 + 649-663, story cards
  87/167 4-bit, 180, vertical titles, boss plates), then STAFF.CHM, TACTDATA, VLZ.
- **Session 41 (phase 8, EVCGDATA cards):** group `cards` (`gfx/cards.tsv`, one row per text piece: erase rect,
  text box, align, size, style w/k; renderer `gfx.render_card_image`: mask + onion-peel inpaint + outlined PT Sans
  Bold quantised to the card's CLUT; DVE or raw DVEB, whichever is smaller). Done: entries 0 (date card), 2
  (Excavation Site), 4, 5 (Kyushu Sogo University / Institute of Archaeology, D21); in game
  `work/qa/shots/phase8/cards_a00.png`. `chm_build` now keeps the archive layout (EVCGDATA is out of index order
  and shares blocks); `gfx.py check` skips the EXE (it crashed on it). EVCGDATA inventory (78 survey rows ->
  entries): story cards 87 (400x240 4-bit), 167 (640x240 4-bit), 180, 240, endings 248/250/252/254/256/258; boss
  plates 41, 101, 103, 129, 159, 161, 163, 174, 176; small vertical brush titles 222-227, 251, 253 (24-40 px
  wide: English needs a wider image or horizontal plate, check how they are drawn); army cards 665-667; HUD
  230/231; YOU WON 142; date spot 143; omake 238/239 and 649-663 (15 event-picture menus); disc swap 646-648.
  Art to keep (D5 proposal): 天 emblems 12-16/261, scenery signs 111, 228, 249, 272, 363, 393, 402, 431, 432,
  438, 451, 459, 468, 569, 602. Later in the session: styles t (text card, whole card redrawn) and d (dark ink on
  paper); done 248-258 (ending cards, "And so X, / who fought with distinction / ... / as the thirteenth
  Himiko—"), 240 (Oribe's father's letter), 143 (This Week's Date Spot). Event op `0x89 h` = show EVCG entry h
  (`docs/re/graphics.md` lists which scripts show which entry). In game: ending card (e_00_0 f13440,
  `work/qa/shots/phase8/ending_card_tadami.png`); **not yet seen**: 240 (try warp chr_13_1, disc 2) and 143
  (FIE_C_*, discs 2/3): rebuild discs 2/3 first. Disc 1 builds, smoke ok, check green.
- **Resume here (phase 8, session 42+):** cards group, in order: 646-648 disc swap ("Please insert DISC n": keep
  the logo; the digit is a blue sprite, move it), 142 YOU WON!!/負け (YOU WON is English already: only 負け ->
  "You Lost"), 230/231 battle HUD (ZMAP1), 665-667 army cards (ZMAP1), 238/239 + 649-663 omake menus (OMAKE*),
  story cards 87/167 (4-bit: extend render_card_image to mode 0) and 180 (tiles out of order), the small vertical
  titles 222-227/251/253 and boss plates (find how they are drawn first: no literal 0x89). Then STAFF.CHM, TACTDATA,
  VLZ images (list below), then the rest of the phase-8 list.
- **Session 40 (phase 8, graphics pilot):** `tools/dve.py`: DVE encoder (format in `docs/re/graphics.md` §DVE; all
  2,583 disc-1 DVE blocks re-encode to identical pixels/CLUT at about the original size; the game's decoder also
  takes raw 8-bit `DVEB`). `tools/gfx.py`: one TSV per group under `gfx/`, renderer per group, `chm_build`, build hook
  (`build.patches` -> `gfx.patches`) and `gfx.verify` in `verify_bins` (untouched entries byte-identical, replaced ones
  same size/mode/CLUT, archive not larger). Fonts: PT Sans (Narrow) Bold, OFL, in `fonts/` (`docs/fonts.md`).
  Pilot: **names** (NAMEDATA.CHM, 78 plates, `gfx/names.tsv`, D20): in game only the top 16 rows show inside the
  red bar; shot `work/qa/shots/phase8/plate_himiko.png` (warp `a_00_0 --build`, f9900). Second group:
  **loading** (EXE TIMs: 読み込み中 card done in game, `loading_card.png`; the ◆読み込み中◆ banner is drawn but its
  screen is not found yet). Disc 1 builds, smoke ok, check green. Discs 2/3 not rebuilt this session (same archive
  and EXE offsets; run `build.py` before any disc-2/3 warp).
- **Graphics plan from session 40 (item 1 in progress, see Resume above):** graphics groups next, in-thread with `tools/gfx.py` (Orca: no subagents),
  each = TSV + renderer + `gfx.py preview` + a zoomed warp shot into `work/qa/shots/phase8/`:
  1. `EVCGDATA.CHM` cards (location/date/boss/ending cards, omake menu, battle HUD art; DVE + DVEB, some cards
     store tiles out of order: `graphics_text.tsv` rows); scenes `a_00_0` (date + 発掘現場 cards), `e_00_r*`.
  2. `STAFF.CHM` credits (414 images; D3 English, D2 romanised; disc 3 adds 0x84884 編曲): needs a credits
     transcription -> English TSV first (graphics_text.tsv has the reviewer transcriptions); credits scene.
  3. `TACTDATA/*.LZD` TIMs (122: unit seals, 勝利/敗北): `lzd.compress`; add `.LZD` TIM support to gfx.verify.
  4. VLZ images (OPENING 18 incl. prologue cards + game over, KAKU 16, PUPPET 13, ZMAP 4, EVENT.BIN 1): write the
     VLZ encoder first (decoder EXE 0x8001B330, same approach as dve.py: test by unicorn round trip).
  5. (done but one shot) find the screen that shows the ◆Loading◆ banner (EXE TIM 0x42C18) and take its shot.
  Then the rest of the phase-8 list below (screen tour sheets + `qa_gate.py`, inkbox, stress saves, textcover,
  polish lines, open bug 1 evmode1 freeze).
- **Session 39 (phase-7 review, `.harness/reviews/himiko-den-renge-en-phase7.md`: all 6 Importants fixed):**
  1. `%s` linted at its longest value: `docs/bin_vars.tsv` (castle 10 / name 12 / item 13, `batches.with_vars`,
     used by `batches.py check` and `boxes_text.py`); a drawn `%s` with no row fails. 2. map_message measured
     (`--qa ZMAP@800917B0`, warp `menu_map_train`): hard wrap after 32 cells, a 32-cell row + `\n` draws no blank
     row -> budget 32 (`work/qa/shots/phase7/map_message_*.png`); castle panel plate grows to "Hisakajima
     Unscouted" (21, warp `zmap3` **disc 3**) -> budget 21. 3. Balanced wrap (`batches.wrap_box`), lint fails a
     paragraph ending on a row under 6 cells; `batches.py rewrap --write` re-wrapped 1965 event entries (words
     unchanged); story verdicts carried by `tools/storywaive.py` (111 chapters, line breaks only; gate 120/120).
     4. Box gate runs in `check.py` (`tests/test_batches.py`). 5. romdiff gets `insert.WriteLog` (every string and
     ref word bin_patches writes; freed room must be zeros; moved strings take only free room); every built `.EVE`
     re-parsed (`build.eve_structure`); a patched file with no spans/log fails (`docs/re/engine.md` §Build romdiff
     gate). 6. `tools/jpleft.py` (jp_left --sjis --orig, every disc's EXE/overlays, TCCMN decompressed): 324 runs,
     all tty/debug strings or the 7 data runs in `docs/jp_known.tsv`; exit 0. Minors: WIDENED gone; D19 flags
     "C%02d"; blank padding (40 strings, `tools/blanks.py`) and C05 are `docs/polish.md` lines for phase 8 shots.
     All 3 discs build, check green (56 tests).
- **Session 38 (phase 7 done):** build lint/romdiff green: `build.verify_bins` romdiffs every patched EXE/overlay
  on every build against `insert.bin_allowed` + `build.ASM_RANGES` (`docs/re/engine.md` §Build romdiff gate;
  `tests/test_build.py` proves it catches a stray byte). Item 3: talisman count is an ASCII digit at byte 38
  (asm, English "Kutani-sama, new / talismans this week: 0."); 周目 card label now strcats "Run " then the digits
  (asm `run_order`; **not yet seen in game**: needs a lap-2 save, phase 8); TCCMN Biwajima maps "Biwajima Out 1".."6"
  / "Biwajima Inner" (tact_map budget 14 with a --qa shot); `、` = ", " is byte-identical in length (no risk). Kept,
  with reasons in engine.md §Code-built strings: save slot "C%02d" (21-byte save-header field) and TACT
  "Tri, Square" (12-cell tact_label budget, ASCII-only font). All 3 discs build, check green, box gate 0, story
  gate 120/120, disc 1 smoke ok, warps tact_tut_menu/menu_save/menu_map_info on the build ok.
- **Phase-8 list (from session 39):** `references/emulator-qa.md`; screen tour + visual QA sheets via the review agent
  (`review_agent.py`, claude), graphics-text rows English in cold-boot shots, inkbox on choice/centred menus,
  stress saves, `textcover.py`. Include a lap-2 save card line ("Run 2") and the weekly talisman report. Settle
  the `docs/polish.md` "Phase-7 review minors" lines with shots (memcard dialogs, save list, TACT popups).
  Release gates to wire into `tools/release.py` (phase 9): `tools/jpleft.py`, `boxes_text.py check`, story gate.
- **Session 37:** 隊長情報 and 兵士情報 class fields are 12 cells (`tools/asm/text.asm` `cap_panel`/`sol_panel` at
  ZMAP 0x800D5800, past ZMAP's end; `insert.GROW_LIMIT` ZMAP now 0x800D5800; `docs/re/engine.md` §Wider panels):
  `Lv`+level move 16 px right, `体` 9 px right and the soldier class starts at x+4. Shots (12 W via `--qa`):
  `work/qa/shots/phase7/info_captain_wide.png`, `info_soldier_wide.png`. `docs/boxes.tsv` info_class = 12,
  `boxes_text.py check` 0 problems. All 3 discs build, check green (test_build allows the new asm ranges and ZMAP's
  growth to the stubs' end), disc 1 smoke ok, `menu_map_info --build` warp ok.
- **(done s38) was: Resume here (phase 7, session 38):** item 3 below (talisman digit, 周目 "Run 2", "Castles %02d", Biwajima labels,
  TACT △・□, ZMAP `、`), then the build lint/romdiff green (`references/pipeline.md` §Checks). Then phase 7 is done.
- **Session 36:** D18: the 軍団情報 row panel is 54 px wider (`tools/asm/text.asm` now also patches ZMAP.BIN; stub
  `army_panel` in the old reader's spare EXE bytes; `docs/re/engine.md` §Wider panels). Name 12 cells, troop class
  12; arrow moved; shot `work/qa/shots/phase7/info_army_wide.png` (warp `menu_map_info --build`, **disc 2**: the
  scene's disc column). Box gate: `info_name` passes (budget 12); only `info_class` left (隊長情報 class to the
  baked `Lv` = 9 cells, 兵士情報 to `体` = 10). New probes: `tools/lua/probe_word.lua` (RAM word), `probe_regs.lua`
  (registers + stack args at an exec breakpoint, `--var AT=.. DISTINCT=1`, needs `--debugger`). All 3 discs build,
  check green, disc 1 smoke ok.
- **(done s37) was: Resume here (phase 7, session 37):** `info_class`: real general classes reach 12 (Demon Rabbit, Rabbit Queen,
  Snakecharmer, Ex-Big Four 11, Mainlander/Sky People/Dragonfolk 10). 隊長情報: find the panel's sprite call (the
  panel texture is ETC.DAT VLZ 0x10140, `tools/vlz.py work/disc2/tree/ZMAP/ETC.DAT --off 10140 --png F`; `Lv` at
  about (188,57)); cover the old `Lv` with a bar piece, draw `Lv` from the texture ~3 cells right, move the `%2d`
  level (ZMAP 0x800B0014 `addiu a0, s4, 0x76`) after it. 兵士情報 (`work/qa/shots/phase5/info_soldier.png`): the
  `体` label (texture VLZ 0x15C10 row panel) 2 cells right, or HP digits. Then set `info_class` to 12 with shots.
- **Session 35:** TCCMN rebuilt (`insert.tccmn_rebuild`: header-addressed sections, TACT copies them to the heap, so
  the file may grow; `docs/re/text.md`). Disc 1 smoke ok; warps on the build ran through for EVENT (e_00_0), TACT
  (tact_tut_menu: "Practice" map plate), KAKU (battle_e_kaku), ZMAP (menu_map_items) and the new scene
  `battle_skill` (方術 list: Time Gain A / Onslaught A / Vigor Mend A). Discs 2/3 build.
- **Session 34:** phase-6 review fixed (the 10 b293 chapters re-reviewed by the review agent: all ok; story gate
  120/120; `review_dispatch.story_verdict` reads the marked word; glossary rows for Pillar of Time, Tenketsu, Wa,
  初詣, 戦車 tank/Chariot...; b175-b180 reviewed, b294 fixes its 2 Importants). Relocation in `insert.bin_patches`
  (`docs/re/engine.md` §Relocated strings; dry run `tools/relocplan.py --bins EVENT,ZMAP,TACT,KAKU,EXE --tsv F`):
  `INSERT_BINS=EVENT,ZMAP,TACT,KAKU,EXE python -X utf8 build.py --disc 1` builds and passes the smoke boot.
- **Resume here (phase 7):**
  1. (done s35) TCCMN; 2. (done s35) overlay warps on the build, disc 2/3 builds.
  **Box gate** (`tools/boxes_text.py check`): green since session 37 (event rows count `{wait}` as a box break).
  3. The items below (Session 31 details: talisman count digit, 周目 "Run 2"
  reorder, save slot "Castles %02d", Biwajima map labels, TACT △・□ widen, ZMAP `、` separator check; Session 30:
  軍団情報/隊長情報 name (7) and class (9) field relayout), then the build lint/romdiff green
  (`references/pipeline.md` §Checks). Every script edit after phase 6 costs its chapter its story verdict:
  after text changes run `pairs.py chapters`, `qa_gate.py init ...`, re-review the NO VERDICT chapters by name
  (`review_dispatch.py --story CHAPTER .. --jobs 3`; named chapters run even with a verdict file).
- **Before release (phase 9):** `docs/polish.md` §Story pass, second review has 115 unticked report lines
  (Minors of the reviews done after the b207-b292 polish). `polish.py prep` (the first round's map rows moved
  to `work/tl/polish/map-story1.tsv`, so prep takes these), `dispatch`, `merge --overwrite --no-copies`, tick,
  then re-review the changed chapters as above. Keep disc drift at 0: EVENT1/EVENT2 same-file lines with the
  same JP and neighbours keep the same English (`polish.py fix`/`prep` add shifted disc copies).
- **Session 33:** last 19 chapters reviewed. b204: the 34 open reports' Importants (many already fixed by
  b199-b203); b205: their 37 disc-2 copies at shifted offsets (`polish.py fix` now adds those); b206: Kiyomizu's
  report lines (EVENT2/N3). Story Minors polish b207-b292 (86 translator batches, 1242 lines; `polish.py prep`
  now reads story reports). Second review of the 116 changed chapters: 10 issue, fixed in b293 (Kyo, Himiko
  reveal, Agano/CHR_09 twin, Oribe, Ai/Io, Tadami "one-girl party" choice, Kiyomizu stomach, coffee gag, harvest
  moon); TANSAKU_p1 ok (its "gap" is alternative companion reactions). Kiyomizu keeps no contractions in calm
  lines; flustered lines keep them.
- **Session 32:** fix batches b199, b200, b203 by hand (`polish.py fix`, new): Kouran "Me" subject (E_00),
  pig-chase directions, おかげで tide, Tenmoku grumble, Kiyomizu full forms (ZMAP1, CHR_07 patrol), D16 stutter
  leftovers (H-Ue, Haeee, S-Takatora game-wide). **Dedup finding:** short identical lines were translated once
  and copied everywhere, so replies stopped answering their scene: そうですね (35, "It does.") and なに？ (27,
  "What was it?") fixed by hand; b201/b202 (`polish.py copies`, translator agent) fitted 19 other shared short
  lines (...Yes, sir / Is it? / Does it? / All right... / laughs, 170 copies changed). `docs/polish-brief.md`
  covers copies batches. Kiyomizu also contracts in her own chapters (FIE_C_07, REN_C_07, CHR_07, OMAKE_07):
  left to the story reviews (she warms up there). Synopsis: Tadami is a Himiko candidate.
- **Session 31 story-pass notes:** Chapters regenerated after every fix (`pairs.py chapters`,
  120 files incl. `_pN` parts), manifest `work/qa/story/manifest.tsv` (qa_gate init). `review_dispatch.py --story
  --jobs 3` was started (reports `docs/reviews/story/<chapter>.md`, verdicts `work/qa/story/verdicts/`; a chapter
  with a verdict file is skipped, so re-running resumes). Then: read each `issue` report, fix Critical/Important
  in fix batches (`polish.py sweep FINDINGS '^ID$' --field id` + write the .out.tsv, or `polish.py prep`-style),
  merge `--overwrite` (`--no-copies` where a copy differs), append a `chapter<TAB>fixed<TAB>note` line in a new
  verdict file, Minors to `docs/polish.md` (then a polish batch), and `qa_gate.py check work/qa/story/manifest.tsv
  work/qa/story/verdicts` must exit 0 (re-run `qa_gate.py init` only if chapter files are regenerated: changed
  chapters lose their verdicts). Then phase 6 is done: set Phase 7.
  **Progress:** the run was killed by Claude Code for low host memory after 33/120 chapters (EVENT0_* and
  EVENT1_B_*, CHR_01/02): 25 ok, 8 issue (EVENT0_E_00_p1, OMAKE_01, OMAKE_05, OMAKE_06, OMAKE_08, OMAKE_14,
  ZMAP1_p1, EVENT1_CHR_01). Re-run with `--jobs 2` and nothing else running; it resumes at the 87 left.
- **Session 31 work:** polish batches b135-b198 (`tools/polish.py`: prep/sweep/rename/stutter/dispatch), sweeps
  for stutters, spelling (American), `~`, term consistency; glossary + style-reference updates; D16/D17.
- **Session 31 details:**
  - EXE reviews b122-b134 done; Importants fixed in b177 (EXE/KAKU/TACT/ZMAP labels and help, Frost General,
    Tenmoku's やすく見られた), b178 (castle menu: full "X Castle" via the new `batches.py merge --no-copies`, D17),
    b179 (map label short form). b175 = b001 Minors, b176 = N0 item descriptions use the equip-list names.
    `merge` now refuses a copy that would not fit its own field.
  - Polish pass: `tools/polish.py prep` made one fix batch per review report (b135-b174 = reports b002..b119,
    map in `work/tl/polish/map.tsv`, findings in `work/tl/polish/bNNN.md`, brief `docs/polish-brief.md`);
    `polish.py dispatch b135..b174 --jobs 2` runs translator agents (reports `work/tl/polish/bNNN.report.md`).
    Then: `batches.py merge b135 .. b174 --overwrite`, tick their polish.md lines; `polish.py prep` again for
    the b122-b134 reports (5 lines added to polish.md).
  - **D16 rename** (decisions.md): done (glossary rows + Avoid entries, SPEAKERS, briefs, `polish.py rename`).
  - `~` sweep: `polish.py sweep work/tl/polish/findings-tilde.md '~'` then dispatch it (after the rename).
  - **Phase-7 items from the EXE reviews** (engine/field work, English chosen): talisman count EVENT@80091D10
    (is the digit patched at a fixed byte offset? English now ends "...this week: 0."; check with `--qa`);
    周目 EXE@800600F4 prints "2Run": reorder to "Run 2" in the card-list builder (EXE 8002721C..80027374);
    save slot `城%02d` EXE@80010ED0 is "C%02d": widen and use "Castles %02d"; Biwajima map labels
    TCCMN@800CF120..1C8 (12 cells) want "Outer Biwajima 1".."6"/"Inner Biwajima"; TACT@800932F8 △・□ is
    "Tri, Square" (12): widen to "Triangle/Square"; ZMAP@80091C5C 、 separator is now ", " (b180; `to_stored` keeps
    a menu string's spaces): check an item list with a `--qa` warp.
- **Session 30 stop (resume here):** the review run was **killed by Claude Code for low host memory** after the
  b119 group. Done: reports b062-b119 (20 groups), all Important items fixed in b133/b134 (glossary gained
  Himemiko, the four 将軍 titles, talisman (お札), police box, category game, divination/fortune stick, Izumo,
  Yamato, High General); Minors listed in `docs/polish.md`. Next, with nothing else running and `--jobs 1` or 2:
  1. `review_dispatch.py b122 .. b134 --per 3 --jobs 1` (EXE/overlay strings + fix batches), digest, fix.
  2. `pairs.py chapters` (regenerate after all fixes), then `review_dispatch.py --story --jobs 1`, `qa_gate.py`.
  3. Polish pass over `docs/polish.md`.
- **Session 30:** b117, b122-b129 translated and merged. Fix batches b130-b132 (built by script, merged with
  `--overwrite`): merge copies identical Japanese into every field, so item, castle and tactic names got one
  English form short enough for the tightest copy (store_item 12, info_equip 13, map_castle 10: castle names
  drop "Castle" there). **D15**: names/classes are held to the 12-cell name plates (`batches.py` WIDENED); the
  軍団情報/隊長情報 name (7) and class (9) fields need a **phase-7 relayout** (`boxes_text.py` still has 7/9).
  Glossary gained the wave-3 terms (four beasts Genbu/Byakko/Suzaku/Seiryu, Endless Sho, Celestial Ring, Demon
  Beast Realm, 気合 Spirit/guts) and short forms for tight fields (Sado Mage, Cast, Hideaway, Shichishito).
  - Reviews: waves 1-3 (b001-b121) digested; EXE groups pending (see the stop note above; a group whose
    report exists is skipped, so re-running resumes).
  - **Names renamed (D14):** 上乃 Ueno -> **Agano**, 清瑞 Seizui -> **Kiyomizu** (the game's own kana; glossary Avoid
    column now flags the old names; `batches.py` SPEAKERS updated). b117/b122-b129 batch files were split before
    the rename: their speaker column may still say Ueno/Seizui (the lint rejects those in output).
  - Polish has a sweep item: `~` used for ～ in ~100 lines (only ♪ may become `~`).
  - Story pass ready: `pairs.py chapters` (120 chapter files) and `review_dispatch.py --story --jobs 2`
    (verdicts in `work/qa/story/verdicts/`, then `qa_gate.py init/check work/qa/story/manifest.tsv ...`). Run it
    once all batches are merged and reviewed.
- **Phase 6 pipeline (session 28):** `tools/batches.py` (split/check/merge/fit/status/terms): identical Japanese is
  batched once and merged into every copy; English is stored word-wrapped at 32 cells x 3 rows per box, extra
  `{wait}` boxes allowed (D13); lint = control codes, ASCII, glossary tables + Avoid, honorifics after Characters
  names, widths (run by `tests/test_batches.py` on all shipped English). Translators: `tools/tl_dispatch.py bNNN..
  --per 4 --jobs 6` (headless `claude -p` with the plugin's translator agent, D12; reports `work/tl/reports/`).
  Reviews: `tools/review_dispatch.py bNNN.. --per 3 --jobs 3` -> `docs/reviews/<first>.review.md`,
  `tools/review_digest.py` prints Critical/Important; fix by editing `work/tl/bNNN.out.tsv` and `batches.py merge
  bNNN --overwrite`; Minors go to `docs/polish.md`. Briefs: `docs/translator-brief.md` (notes from earlier batches),
  `docs/reviewer-brief.md`; `docs/synopsis.md`, `docs/style-reference.md`, `glossary.md` (terms merged from the
  reports' NEW TERM lines between waves, then `batches.py terms` for unstarted batches).
- **Next (phase 6):** (1) finish wave 3 (b062-b121) and its reviews, wave-2 reviews (b007..b061); (2) the 1,558
  drawn EXE/overlay strings: `batches.py split --bin` (limits from docs/bin_groups.tsv + boxes.tsv; names/items
  fit their fields: check `max` bytes vs relocation in phase 7); (3) story pass per chapter (`references/
  translation.md` §Review: a chapter writer `tools/pairs.py --chapters`, `qa_gate.py` manifest in
  `work/qa/story/`); (4) polish pass over `docs/polish.md`. Phase-5 hand-off items that carry forward:
  - 3 STATIC rows with code evidence but no shot of their own strings (tact_popup, tact_msg, spell_name's
    `%-12s` list): phase 8 coverage (leads in session 23).
  - Save title `会議　　城` in every save/load list is read from the card (the original game wrote the test
    cards): check in phase 7/8 with a save made in the English build; the card header title (BIOS card manager)
    must stay Shift-JIS (full-width letters if anything).
  - Budgets marked JP-width in `docs/boxes.tsv` need a `--qa` relocation test in phase 7 before going wider.
- **Session 27 (phase 5 closed):** the marker tour (`sh work/qa/glyph_tour.sh`, `--debugger --probe
  tools/lua/probe_glyph.lua`, one warp.py per scene) ended 20:41 (`ALL DONE`): every scene in `scenes.tsv` but n0_2
  probed (chr_10_2 rc=1 is a pcsx heap-corruption exit *after* `final frame 12500`, log complete). `glyphscan.py`
  over all 240 runs (minus `glyph_orig`, the original-disc control): only `会議　　城` (3 chains, the save list,
  explained in session 25: card data). **n0_2 hangs at f10200 under `--debugger`** on every try (also without the
  probe; first log kept in `work/qa/n0_2_hang/`), right after the council advice box (EVENT `E52.` marker,
  `f010200.png`): see open bug 1. Without the debugger n0_2 runs to f12500 (rc=0) and its shots show only markers;
  disc 3's N0 is a different script from disc 2's (n0_1), so its text has only extraction-check + shot coverage.
- **Session 24:**
  - New leftover-Japanese probe `tools/lua/probe_glyph.lua` (hooks the glyph lookup EXE 0x8001C5C4, logs every
    Shift-JIS / half-width kana text drawn per caller chain) + `tools/glyphscan.py` (decodes the logs ->
    `work/qa/glyphscan.tsv`, exit 1 if any; `tests/test_glyphscan.py`). On the original disc (`a_00_0`) it logs the
    dialogue, so it works; ~1 min per 12,000-frame scene under `--debugger`. Text drawn as graphics is not seen.
  - Marker tour `warp.py --all --build --debugger --jobs 2 --probe tools/lua/probe_glyph.lua` was **killed by Claude
    Code for low host memory after 43 scenes** (battle_e_kaku, battle_n_move, game_over, load2/3, menu_*; the
    old probe_strings logs of every scene were copied to `work/qa/probe_logs_s23/` first). Scenes still to scan =
    every `work/qa/warp/<scene>/log.txt` without the line `probe_glyph: on`: run those with `--jobs 1`, nothing else
    open, in batches of ~40 (the 21 `e_00_*` variants are 48,000 frames, ~4 min each).
  - Result so far: only one Japanese text, `会議　　城` (save title) in every save/load list (chain EXE 8001DDB0 <-
    8001DA28, frames 2600/3751/5202). It is EXE@80010EB0 `会議　　` + EXE@800600FC `　城` (castle name), most likely
    read from the save on the test cards, which the original game wrote (all `edit_*.mcd` come from evmode7). Check
    in phase 7/8 with a save made in the English build; the card header title (BIOS card manager) must stay
    Shift-JIS, so it may need full-width letters there.
  - The 3 STATIC rows (tact_popup, tact_msg, spell_name) carry to phase 8 coverage (code evidence in session 23).
    Next 1 (probe re-run) is done apart from evmode1 (open bug 1: runs to f10450).
- **Session 23:** (run dirs `work/qa/warp/m5_*`; routes in `work/qa/m5_*_press.txt`)
  - warp.lua PRESS step `*ITEMS` = poke ITEMS once (log `press poke`), next to `!ITEMS` (every frame).
  - **equip_desc 28 / council_help 32** (`equip_list.png`, m5_equip4 p19): the 装備 item list opens on evmode2 with
    every item owned: owned-item bitfield 0x800609E4..E9 (45 bits, MSB first; EVENT 0x800A9898 builds the list at
    0x800D63B8 skipping equipped ids), POKE `0x800609E4..E9=255`, press `6 up;40 -;6 circle;90 -;6 circle`.
  - **TACT 道具**: the army item counts are bytes 0x80087322..35 (TACT item records [0x800BEB0C], 12 bytes, +8 ->
    count; `!` hold them = 3): 道具 then opens (left on the cross) with store_item names and the tact_skill_desc box
    as the item effect line (m5_items2 p48). The verb popup 使う/食べる.. only opens for items with record +5 == 1.
  - **PAUSE** (`tact_pause.png`, m5_items p64, original disc): new group tact_pause 10.
  - **Victory**: one-shot poke `*0x800BCDB4=1` after the battle starts (m5_vict) -> 勝利 art, EXP screen with the
    tact_result label (T91/T95), then ZMAP and the council report. `tact_result` 24 (`tact_result.png`).
    0x800BCDB4 = outcome (1 win, victory.lzd; TACT end state machine 0x800A096C, jump table 0x8009262C).
  - **tact_label** 12 (tact_units.png); split off by hand rows: tact_pause, tact_popup (8: 48 px panel, STATIC).
  - **tact_msg** (STATIC 40): all lines go through 0x800B7830 (message anchored to unit +0x20c). Entrance lines by
    general id +6 (0x1f/0x20/0x29/0x2b, else 敵増援を確認) when a unit arrives (0x800977A8: needs 0x800BEA18 != 0,
    0x800BDD48 == 0, unit +0x10/+0x12 <= 0); retreat lines on a victory by battle id 0x800607B0 - 9 (table
    0x8009266C). Poking 0x800BEA18=1 (m5_msg) or victory with 0x800607B0=9 (m5_retreat) showed none: the message
    needs the enemy unit on the field. Lead: a story battle whose enemy general arrives (兎音/兎奈美 battle).
  - **spell_name** (12, STATIC list): KAKU 0x800A97F4/0x800ABAA8 hand the duel-spell name to 0x800A42A4 ->
    pointer 0x800C81E8 -> callout 0x800A2CF0 (same callers as kaku_callout, shot); KAKU 0x800A1578 lists them with
    `%-12s %2d`. Duels in battle_n_move reach KAKU (m5_duel f9440+, K49 help bar) but plain button presses cast
    nothing (m5_duel2, every army record +0x22..24 = 48/40/36, +0x25 = 60). Lead: KAKU controls from the kaku_help
    lines (K48 select a character, K50 ＊か＊か＊ to act), or probe_strings.lua on m5_duel2's route.
  - Unit table 0x800C6C70 (0x26C each): +0 index, +2 side slot, +6 general id, +0x24 HP; enemies from unit 10.
- **Session 22:**
  - **Extraction gap closed:** `TACTDATA/TCCMN.LZD` (LZSS, same on all discs) holds 82 TACT strings: 37 方術 ability
    names (時増期甲..天の磐舟) and 45 battle-map names (練習面, 鹿谷城, 枇杷島外部１..). They showed as Japanese in the
    marker build. Now `script/bin/TCCMN.json` (ids = RAM address, base 0x800C0468), written back re-encoded
    (`insert.LZD_BINS`; 38,4xx bytes, fits its 19 sectors); `sjscan.runs(kana=False)` for TCCMN (kanji-only
    names; every other binary's kanji-only runs checked: noise). Details `docs/re/text.md`. Marker build rebuilt
    (all 3 discs, sha1 disc 2 0dc48c3d…).
  - Real-battle 方術 list reached: warp.lua PRESS step `!ITEMS` = hold-poke every frame (put it first in the route);
    battle general abilities/spells come from the army table (docs/re/flow.md "Battle generals"). Route (scene
    battle_n_move press with `!v0.70=3,0x80053797=0,0x80053798=12,0x80053799=24,0x8005379A=51,0x8005379B=57,
    0x8005379C=54,0x8005379D=40,0x8005391F=32,0x80053920=36,0x80053921=33,0x80053922=45,0x80053923=42,
    0x80053924=39,0x80053925=40;` prepended and `@+0x800608E0=3;300 -;300 -;6 start;300 -;6 circle;90 -;6 right;
    30 -;6 circle;120 -;6 down;30 -` after the battle starts) -> `work/qa/warp/m5_tactskill` p48.
  - Measured (`work/qa/shots/phase5/tact_skill.png`, `tact_map.png`): new groups `tact_skill` 15 (TCCMN names,
    column to the count), `tact_skill_desc` 26 (TACT@800911B0..8009130C effect lines, split off tact_label; box
    hugs the text at the right edge), `tact_map` 12 (TCCMN map names, auto-sized plate top left). tact_label is now
    12 cells max (unit names, 無し/不明, item verbs, PAUSE/勝ち/負け, help ON/OFF).
  - Leads for the 6 left: **spell_name** = EXE duel spells (army +0x22, table 0x800562E8, 烈風/黄泉の星降り): the
    general needs them AND a KAKU duel (enemy contact: `m5_tactpanel2` reached a KAKU duel ~f8500 by waiting;
    the duelists were not the poked generals, so poke every army record's +0x22/+0x25, or find the duel general).
    **道具** (tact_label item verbs 使う/食べる/捨てる/壊す): greyed unless 0x800BD11C > 0 (army item count, filled in
    the loop at TACT 0x800B3BC0: from the map 道具一覧 store? try card `edit_store.mcd` instead of edit_rich).
    tact_result/tact_msg: a won battle / enemy retreat (a strong poked general, or poke enemy HP). equip_desc/
    council_help as session 21.
- **Session 21:** measured (shots in `work/qa/shots/phase5/`, run dirs `work/qa/warp/m5_*`):
  - choices: op 87 = one centred box sized from the longest option (`choice` 32: `--qa` test in `m5_chr04q`, a
    32-byte option draws clean, 40 bytes break the frame; scene `chr_04_1 --var "POKE='v3.1=14'"`, choice at
    f11064). Op C0 = three fixed-width plates from x = the op's first arg (0x64 x42, 0x8C x2, 0xA6 x7) to x+152:
    new group `choice_plate` 23 (ids `.0 .1 .2`, `boxes_text.text_rows`, test
    `test_op_c0_options_are_plates_and_op_87_options_a_box`; a 32-char option draws no plates, 24 draws; scene
    `chr_10_1 --var "POKE='v3.1=4'"`, plates f10856; stop the mash there with `--var "PRESS='30 -;6 circle;600 -'"
    --var PRESS_AT=1368`). CHR_* scripts open with a section table `01 14 10 01 00 00 29 10 VV ..` = v3.1 == VV.
  - save list (menu_save f3750, `save_list.png`): card_slot 26, save_slot 24 (auto-sized box); memcard_msg 42 = the
    card_msg box; kaku_skill = the callout box (K325 is a kaku_skill string) 40.
  - gift_name dropped: the 贈り物 receiver label (EVENT 0x800B11E4 via draw wrapper 0x8009D6F8, ra 8009D734 now
    `skip`) is never on screen, even a 7-char `--qa` name (`gift_name_qa.png`); removed from the name-table range.
  - equipped items show when RAM 0x800609E0+char holds an item id < 0x2D (EVENT 0x800AB1F4; table 0x800BAA0C):
    `warp.py evmode2 --var "POKE='0x80060119=2,0x800609E0=1,0x800609E1=2'"` (`m5_equip3`, `equip_items.png`):
    equip_item 20 (brush stroke grows with the name; past 12 cells needs a `--qa` test).
  - TACT split off `tact_label` by hand rows (58): tact_help 28, tact_cmd 4 (fixed cross spots: English needs
    engine work or 4-cell words), tact_confirm 20 (`tact_tut_defeat` f22560), tact_terrain 12, tact_cost 10,
    tact_timer 8, tact_time_unit 2 (分/秒). Shots: `tact_cross.png`, `tact_terrain.png`, `tact_units.png`,
    `tact_timer.png`, `tact_retreat.png`.
  - Left, with leads: **tact_label** still holds EXE names/titles (unit name plate and unit-list rows: 12 cells,
    `tact_units.png`), 無し/不明 (unit-list row, 12) and unseen TACT strings: 方術 effect lines 800911B0..8009130C
    (26 cells) + －－－－－, item commands 使う/食べる/捨てる/壊す (800933xx), 位置/十字釦/サイズ/△・□, ＰＡＵＳＥ/＊戦闘＊/
    勝ち/負け/引分け, ヘルプＯＮ/ＯＦＦ. The tutorial and `battle_n_move` routes never open the 道具/方術 panels (the
    tutorial unit has none): write a route in a real battle with a general who has spells/items (select the unit
    first, then the cross), then split these by hand rows and set tact_label = 12. **spell_name** (EXE 方術 list,
    12) is in that 方術 panel. **tact_result** (方術を修得！/完勝/突破/提案/天運) = a TACT win screen; **tact_msg**
    (enemy entrance/retreat lines, \n rows) = a battle with that enemy. **equip_desc**/**council_help**: the 装備
    item list (L2 sorts it, START ends) opens from an item slot; the owned-item array is not found yet (only the
    equipped bytes at 0x800609E0).
  - build/ is the plain marker build again (disc 2 rebuilt after the `--qa` tests, sha1 12ffce9d…).
- **Session 20:** e_00_h00 probe re-run to the end (no `ra:?:` keys left; `groups --fresh` 2,667 rows). `groups`:
  a hand row is now really the last word: the string's probe rows are dropped too (test
  `test_a_hand_row_replaces_the_probe_rows_of_its_string`). Hand rows: KAKU fighter table 80092CEC..80093540 split
  by the record field that points at the string (pointer at +0x14 mod 0x20 = name -> kaku_name 106, any other =
  skill -> kaku_skill 93; records 0x20 bytes at 800C27xx..800C3B94); ZMAP@800918C0 (end-turn confirm) ->
  map_message; EVENT@80093370 (贈り物がありません) -> new gift_empty. KAKU debug menu callers -> `debug`.
  Measured (shots in `work/qa/shots/phase5/`, from `warp.py SCENE --build --shot-every N --as m5_SCENE`, dirs
  `work/qa/warp/m5_*`): council_msg = event window (self 32), kaku_help 45, kaku_name 12, kaku_callout 40 (free
  text, now empty: callout strings are kaku_skill), map_menu 10 / choice_map 6 / map_castle 10 / map_castle_panel
  14 (auto-sized plates, JP-width), map_pick_name 10 (untested growth), gift_list 16, gift_empty 18, equip_name 6.
  Leads for the rest: tact_label mixes boxes (TACT caller 0x800B8614 draws unit names ~12 cells, the top-right
  message bar 28 cells `T169` in `m5_tact/f010500.png`, command-cross plates, terrain/移動コスト/残り時間 panels):
  split TACT@ strings off by hand like KAKU. kaku_skill: drawn by KAKU 0x800A0EC0 at f10886 in `kaku` (K404-406)
  but not visible in `m5_kaku` f10880-10900 shots: find it (top bar?). equip_*: the 装備 screen lists are empty
  with every save tried (edit_ok, edit_store: equipment is not the 道具一覧 store); find the equipment inventory in
  RAM/save. card_slot/save_slot: the load list is never on screen in `load2` (route picks at once; `m5_load2b` has
  10-frame shots to 2800, not yet read); try menu_save. choice (op 87): `m5_chr10b` (chr_10_1, mash 20, 20000 f,
  not yet read) should reach CHR_10's choice after 8 lines.
- **Session 19:** `boxes_text.py groups`: an unseen table member now takes the *nearest* probed member, in its own
  array (a run is cut where the pointed-to strings jump > 0x60 in the pool, `segments`), in phase with the record
  period (2-4, on the positional run: `period`); hand rows (`how = hand`) block table rows. Result: info_grade 179
  -> 14 (F..S only), store_desc 78 -> 24 (descriptions only), equip_item 1 -> 44 names (equip_desc = descriptions).
  ZMAP 方術 names/effects (80093498..800937C4) -> hand rows `map_spell`/`map_spell_desc` (range row removed); EXE
  enemy castle-lord titles 80011280/B0/304/314/320 (10-12 cells) -> hand rows `tact_label` only (the 情報 class
  field is 9 cells). `as_drawn`: bin text is measured with `{0A}` as a line break, `{wait}` 0 cells, pad icons
  `{10}`-`{13}` 2 cells. New `boxes_text.py tag X269 Z483..` = marker tag on a shot -> id, groups, JP, cells.
  Measured (shots in `work/qa/shots/phase5/`, notes in `docs/boxes.tsv`): store_item 12, store_kind 5, store_desc
  28 (`marker_map_store.png`); info_name 7, info_class 9 (`info_army.png`, `info_captain.png`), info_equip 13,
  info_grade 2, info_blank/map_spell 12/map_spell_desc 22 (`info_spell.png`: 方術情報 page, menu_map_info f6000);
  memory card menu_title 28 / menu_list 23 / card_msg 34 (`memcard.png`, menu_save f2400/f2700: the box grows to
  its longest line and centres, so these are JP-width budgets); map_prompt 48 (bar grows and centres, JP-width),
  map_message self 30 (box 32 cells, one 58-cell JP line: wraps by itself; verify the wrap point with `--qa` in
  phase 7), ring_cmd 6 (fixed plate). Probe re-run of `omake_2 omake_01_0 omake_a_0 omake_b_0` done (bt= lines);
  `e_00_h00` (48,000 frames) was still running at hand-back: if its log has `bt=`, run `groups --fresh` (Next 1).
- **Session 18:** hand ranges in `docs/bin_ranges.tsv` for all 693 remaining unseen strings (EXE name/class/spell
  tables, EVENT advice/castle/injury lines, ZMAP messages/prompts/name-reading table/方術 table, TACT battle lines);
  new groups `spell_name` (TACT 方術 list), `council_help` (Ｌ２ボタンでアイテム整列, ＳＴＡＲＴで終了), `tact_msg`
  (enemy entrance/retreat lines, up to 4 rows), `tact_result` (基本/天運/完勝), all still without a scene shot.
  `lui_consumer` now also takes a printf whose a0 is set in the jal's delay slot (EXE `敵{0A}`; test extended).
  `docs/bin_callers.tsv`: TACT debug printf `%s` callers -> tty, KAKU 0x800A26A8/0x800A26CC (direct calls of the
  draw routine) -> kaku_name. Probe re-run batch 1 (`tact_tut_menu tact_tut_defeat title_menu a_00_0 zmap1_0
  n0_1 n1_1 n2_1 n3_1`) 9/9 ok with `bt=`; batch 2 was reaped by Claude Code for low host memory after `omake_0`
  and `omake_1`. Still on old logs: `omake_2 omake_01_0 omake_a_0 omake_b_0 e_00_h00`, and evmode1 (`--frames
  10450`). The only `ra:?:` keys left (EXE 8001DD44/8001DDB0/80025EB0/80025F5C/80026A38, memory card screens)
  come from e_00_h00's old log; their callers are already named (menu_title/menu_list/card_msg/card_slot), so a
  re-run of e_00_h00 clears them. `groups --fresh` over all 53 dirs: 3,312 rows, 1,789 strings, 0 unseen.
  **Found (shots `menu_map_info` f5400/f5700):** the `ptr_tables` rule runs across record fields, so groups mix
  boxes: `info_equip`/`info_grade` hold the 22-cell 方術 descriptions (おとりで敵を引き寄せる) while the 隊長情報
  weapon field (Z340.abcde) has ~13 cells; `store_desc` holds the 44-cell prompt 耶牟原城を攻めてよろしいですか？;
  `gift_name`/`info_name` hold race/class words (天空人). A group's budget must come from one box, so split these
  before measuring (per-table hand rows, or stop `ptr_tables` at a stride that crosses fields).
  Measured so far (in-place markers fill the JP width; 2x shots): 道具一覧 item column = 12 cells to the `x`
  count (`marker_map_store.png`); 軍団情報 name field ~7 cells, 隊長情報 weapon/armour ~13 cells.
- **Session 17:** `boxes_text.py groups` now adds, after probe and table rows: (1) `static:tty` = every code ref
  loads the string into a0 right before a jal to the BIOS printf stub (EXE 0x8002FEC4, found by its A0:3F words)
  or TACT's debug printf (55 strings, all debug dumps; `test_tty_only_needs_the_string_in_a0_up_to_a_printf_jal`);
  (2) `range:` rows from the new hand file `docs/bin_ranges.tsv` (BIN lo hi groups reason), which fill only strings
  no probe, table or printf rule reached. Groups `tty`, `debug`, `nontext` are left out of the gate (`NOT_DRAWN`;
  the marker build still writes them, so the phase-8 marker tour shows any that are drawn after all). Ranges done:
  all of KAKU (name/skill table 80092CEC..80093540 -> kaku_name+kaku_skill, help 80091CA4.. -> kaku_help, debug
  menus/dumps -> debug, glyph list 80091340 -> nontext) and EXE 8001033C..80011624 (memcard/disc messages ->
  new group `memcard_msg`, save file list -> new `save_slot`, both still need a scene and a shot). Static
  same-function inference was tried (scratch) and dropped: only ~29 hits, some wrong.
  Probe batch 1 (`game_over tact_tut_menu tact_tut_defeat title_menu a_00_0 zmap1_0 n0_1 n1_1 n2_1`) was started
  in the background at 12:10; game_over finished (631 `bt=` lines). Check which of the 9 logs have `bt=`
  (`grep -c bt= work/qa/warp/<scene>/log.txt`) and re-run the ones without.
- **Session 16:** probe re-run (`--jobs 1`, batches) on load2..battle_e_kaku (25 scenes, all ok, ~1.5 min each);
  Claude Code reaped the second batch for low host memory before `game_over`. `docs/bin_callers.tsv` now names 33
  groups (equip_item/desc/name, gift_list, council_msg, menu_list/title, card_msg/slot, tact_label, kaku_skill/
  name/callout/help/debug, info_grade/equip/class/name/blank, store_item/desc/kind, map_menu/prompt/message/
  castle/castle_panel/pick_name, ring_cmd, choice_map). `docs/bin_groups.tsv`: 1,357 rows, 637 strings; the
  remaining `ra:?:` keys come from the 16 scenes still on old logs.
- **Session 15:** `build/` rebuilt (`build.py --marker`, all 3 discs, 2026-12-09 11:0x, the N0 fix in). The "3,000
  rows" for ra:8009CDDC were duplicates (one row per probed seed of a table): now one row per (string, group), 1,062
  rows / 637 strings. Found: ZMAP 0x8009CDA0 is a draw wrapper around EXE 0x8001CA44 (the draw routine nearly every
  box calls), and `ra=800306D0` is vsprintf's `%s` memmove, so both hid the real box. `probe_strings.lua` now logs
  `bt=` (stack words that are return addresses, each `ADDR:CALLWORD`) and `call=` (word at ra-8); `boxes_text.py`
  keys callers `BIN:ADDR` (the call word picks the overlay: they share addresses) and climbs past callers named `up`
  in the new `docs/bin_callers.tsv` (`tty` = TACT debug printf 0x800ADDD0 -> BIOS printf A0:3F, kept out of the
  gate like op F5). Per-address log cap 8 (staff roll's 0x80091FE4 is live data at a string address: 9,000 lines).
  `docs/boxes.tsv` started (event row). Choice box: ZMAP `ra=800A41E8` reads はい/いいえ in `menu_map_turn` (via ZMAP
  0x800ADD30), so its shot is in that scene.
  The full probe tour (53 scenes) was stopped by Claude Code for low host memory after 12 scenes (title..evmode7
  have new logs; the rest old logs, keyed `?:ADDR`).
- **Session 14:** every N0 scene (evmode1-5/7, n0_1, menu_map_turn) froze right after the load in *every* build,
  normal too, not only under the probe: `text.asm` patched the second malloc's size (0x80093644) instead of the
  script buffer's (delay slot 0x80093640), so N0 (77 KB normal, 109 KB marker) overflowed 64 KB. Fixed, tested
  (`test_asm_writes_only_its_ranges`), `docs/re/engine.md`. n0_1 now runs to the end with N0 markers on screen.
  The probe tour of the 44 non-N0 scenes (session 13 run, 04:16-07:32, fixed probe) is valid: its logs are in
  `work/qa/warp/<scene>/log.txt`. `insert.py` has bisect switches `INSERT_BINS=EXE,ZMAP` / `INSERT_BIN_IDS=lo:hi`
  (env) to limit which binary strings a build edits. Scratch probes: `work/qa/pc_every.lua` (pc/ra every frame
  from AT), `work/qa/bp_sprintf.lua`. Note: warp scenes' disc is column 2 of `scenes.tsv` (evmode1 = disc 2): a
  `build.py --disc 1` does not change what it runs.
- **Session 13:** the overlays (EVENT/ZMAP/TACT/KAKU.BIN) load at the same addresses, so `boxes_text.py groups`
  credited a read to every overlay's string at that address, and raw copies too: 649 strings "seen", mostly false.
  Now a read counts only when the logged bytes match that string's marker bytes (`marker_heads`, tails included;
  `tests/test_boxes_text.py`); `groups --fresh` drops earlier probe rows (hand rows kept). `probe_strings.lua` now
  keys its once-only log on (addr, ra, bytes): before, a caller's read in one overlay hid the same caller reading
  another overlay's string at that address later. With the old logs: 151 strings seen, 1,638 bin rows unseen.
  The re-run of all 51 probe scenes (`work/qa/probe_dirs.txt`, `--jobs 3`) was killed by Claude Code for low host
  memory after ~8 scenes (title, staff1/3, zmap2/3, n0_1 done; kaku, tact, evmode1/2 partial): re-run with
  `--jobs 1` as a background task and nothing else running.
  Choice box: `zmap1_0` never shows ZMAP1's はい/いいえ (11000 f, `probe_ptr` PTR 800D27BC never pointed at text):
  that choice is the save prompt 記録しますか？ (ZMAP1@00219/00224), so look for it in `menu_map_save` shots.
  Last build: disc 1 `build.py --disc 1 --marker`, 2026-12-09: boots; `a_00_0` (EVENT) and `zmap1_0` (ZMAP-run
  script, interpreter 2) show `[id] The quick brown fox...` markers in Latin. Identity build still `build.py --verify`.
- **Session 11:** the wrong glyphs were `text.asm` patching 0x800 bytes late (armips header size; the old readers
  ran). Fixed + `test_asm_writes_only_its_ranges`. Font D10: the game's 6 px half-width ASCII; torture line ok
  (`work/qa/shots/phase5/`); event box wraps by itself at 32 cells, 3 rows (`docs/re/engine.md` §Renderer).
  `tools/lua/probe_grid.lua` logs the event text grid.
  Choices: `insert.py` now rewrites op 87/C0 choices and F5 printf inline (marker: `[id] ...` per option, printf
  keeps its `%d`); `test_marker_rewrites_choices_inline`; all 145 scripts fit their buffers in marker mode.
  `tools/lua/probe_ptr.lua` logs a pointer word and its string (choice window: EVENT `--var "PTR='800D6334'"`,
  ZMAP `'800D27BC'`; hex vars must be quoted as Lua strings, an unquoted one crashed the emulator at boot).
- **Phase 5 so far (session 10, `docs/re/engine.md`):**
  - `tools/asm/text.asm` (armips, run by `build.py`): both text readers replaced by a bank-reference copier;
    EVENT.BIN script buffer 0x10000 -> 0x20000. `tools/insert.py` (`stats`): op-85 text -> `1F lo hi 00` + bank
    appended to the EVE file, jumps re-based; untranslated lines expanded so a normal build shows Japanese.
    `tests/test_insert.py`. `eve.py` parses the ref form.
  - `build.py --marker` (every line `[short id] filler`, `insert.marker`), `--qa ID=text` overrides; grown files
    move to the track end with a dummy left in the hole (without it the boot hung, see engine.md).
  - `warp.py --build` now warps with the build's own EVE files (HEAD/ZFILE from `build/stage/`), plus `--debugger`,
    `--mash N`, `--shot-every N`. Probes: `tools/lua/probe_text.lua` (each line's ref and bank text),
    `probe_watch.lua` (who reads/writes an address), `probe_cdlog.lua` (file loads, CD seeks), `probe_pc.lua`.
  - Found: EVENT lays text out on a 40x3 byte grid (0x800D5810, routine 0x800A73C8): single bytes take 6 px, SJIS
    12 px, it wraps by itself at the window width.
- **Session 12:** EXE/overlay strings are in the marker build, written in place (`insert.bin_patches`, same byte
  length, tag `X155.abc..`; `docs/re/engine.md` §EXE/overlay strings). Seen in-game: map 道具 list, description,
  ring (`work/qa/shots/phase5/marker_map_store.png`). Linker-shared string tails are skipped (TACT@800911E8).
  F5 printf **verified** TTY-only (handler EVENT 0x800A3268), left out of the width gate.
  Width-gate tooling: `tools/boxes_text.py starts|groups|text|check` (TEXT.tsv for `boxes.py`: event, choice per
  option, bin strings by `docs/bin_groups.tsv`); probe `tools/lua/probe_strings.lua` (read breakpoints, needs
  `--debugger`) logs which caller (`ra`) reads each bin string. `docs/bin_groups.tsv` so far from 13 scenes
  (title, staff1/3, zmap2/3, tact, kaku, evmode1-5/7): 231 of 1,789 strings, auto-named `ra:XXXXXXXX`.
  The probe tour of the other ~36 scenes (menus, battles, council, zmap1_0, a_00_0, e_00_h00) was stopped by Claude
  Code for low host memory (3 debugger emulators at once): rerun with `--jobs 1` or 2.
- **Done (phase 5; the work list as it stood, all items done or carried as noted in Next):**
  0. Done (session 23): `boxes_text.py check` exits 0. Three rows are STATIC (code evidence, no shot of their own
     strings): tact_popup, tact_msg, spell_name's %-12s list. Get a shot for each (Session 23 leads) or carry them
     to phase 8 coverage and say so in the phase-5 hand-off.
  1. Re-run the probe on the 5 scenes still on old logs: `omake_2 omake_01_0 omake_a_0 omake_b_0 e_00_h00`
     (session 19: the four omake done), `--jobs 1`, nothing else open (~1.5 min a scene):
     `warp.py <scenes> --build --debugger --jobs 1 --probe tools/lua/probe_strings.lua --var
     "STARTS='<abs path>/work/qa/strings_starts.txt'"`, and evmode1 alone with `--frames 10450` (open bug 1).
     Then `boxes_text.py groups --fresh $(cat work/qa/probe_dirs.txt)` (every key should be `BIN:ADDR`, no `?:`);
     name new callers in `docs/bin_callers.tsv` (`ra<TAB>group`, `skip` for copies/compares that are not drawing).
     Unseen strings are done (session 18: 0); a re-run only adds probe rows, ranges fill what no probe reaches.
     Split the mixed groups (see session 18) so each group is one box.
     Known weak spots: the backtrace is 6 stack words, often stale (sprintf frames: `EXE:80046AA4`, `EXE:800425E4`,
     `EVENT/ZMAP:80095F24` are named `up` for that); `EXE:800306D0>EXE:80044854` (map message %s arg) has no real
     caller in reach, so a deeper backtrace (or one that keeps only words whose call word is a jal to sprintf) would
     help. `ptr_tables` (stride <= 0x10) runs across record fields: the 情報 table gives ~118 strings four groups
     each (info_grade/info_equip), the smallest budget wins; split it if that budget is too tight.
  2. Choice box in-game: ZMAP1's はい/いいえ is the save prompt, so try `menu_map_save` with `--shot-every 10`
     and `probe_ptr.lua --var "PTR='800D27BC'"`; also one op-87 EVENT choice (FIE_C_01 after 4 lines, a talk the
     map triggers; not reached in 13000 f).
  3. `docs/boxes.tsv`: one row per group (event = self 32, 3 rows, `torture_ruler.png`; choice; each bin group:
     line_max from a zoomed marker shot; in place the marker fills the JP width, so wider budgets need a `--qa`
     relocation test in phase 7: note them as JP-width). `boxes_text.py check` must exit 0.
  4. Marker tour over all scenes for anything still Japanese: with `--debugger --probe tools/lua/probe_glyph.lua`
     (session 24: 43 done, see there), then `python -X utf8 tools/glyphscan.py` over every run; extract or explain
     each chain it lists. Done session 27.
- **Done (phase 4):** `tools/extract.py dump|check`, codecs `tools/codec.py`, format `docs/text-format.md`, findings
  in `docs/re/text.md` §Extraction. `script/eve/` 145 JSON (one per unique script; `copies` = every disc path with
  the same bytes): 37,827 lines, 500 choices, 30 printf. `script/bin/` 1,796 EXE/overlay strings with `refs` (pointer
  words, lui/addiu pairs) and `max` (in-place room); `noise.tsv` = reviewed non-text runs. `tests/test_extract.py`
  (in Check, ~2 s): codec units; every entry re-encodes to its original bytes, every EVE byte is parsed, every
  Japanese run in the binaries is extracted or waived, and `script/` matches the discs (ids, jp, refs, max).
  Not covered: text inside images (graphics survey), data files other than TCCMN.LZD (checked: no plain text),
  strings built by code from immediates (the marker build shows those).
- **Done (phase 3):** `build.py` (`--verify` fails unless identical, `--disc N`): dumps each disc once into
  `work/build/discN/` with `dumpsxiso -l -e pcm` (LBAs pinned, CD-DA kept raw), repacks with mkpsxiso, splits disc 1
  back into its three track files and copies the original cues into `build/`. Edited files go in through
  `build.patches(disc)` ({disc path: bytes}, staged in `build/stage/`); a file that grows past its sectors is refused
  until a phase adds LBA moves. Tests: `tests/test_build.py` (identity per disc, marked slow, ~10 s; staging rules).
- **Done (phase 1):** recon complete: disc layout, EVE bytecode and text, font, other text sites, pointer forms,
  size limits, heap, graphics survey (`docs/re/`).
- **Done (phase 2):**
  - Game flow RE (`docs/re/flow.md`), save format (`docs/re/save.md`), `tools/debug/save.py` + `save_layout.tsv`.
  - `tools/debug/warp.py` + `warp.lua` + `scenes.tsv` (generated by `mkscenes.py`; hand rows in its HAND list):
    every EVE script on each disc, overlays, EVENT.BIN modes `evmode1-5,7`, load scenes `load2` (disc 2) and
    `load3` (disc 3, save edited with `--field disc=2`), council menus `menu_*`, live-map menus `menu_map*`
    (map menu, items, save, end turn, castle command ring, 情報 unit list/detail/roster), `menu_gift_list`
    (every gift owned), `title_menu` (cold boot, no warp: new game/continue/vibration/sound), ending variants
    `e_00_h00..h15` (v3.2) and `e_00_r2..r6` (v3.1).
  - Session 3: warp.py `--as NAME` (try `--var PRESS=...` variants into separate dirs), timeout scales with frames
    (evmode4 was a timeout, not a hang), title mode (scenes with no eve/ovl/card: `tools/routes/title.txt`).
  - Visual review of every scene's final frame (7 sheets, read in this session): content shows everywhere except
    as noted below. OMAKE_07.. show their pictures, then the "DISC 3 と交換" prompt when handing back to the
    menu; `omake_1`/`omake_2` show only the "DISC 1 と交換" prompt (the menu is on disc 1): keep them as the
    scenes for that prompt graphic. B_/C_/N1 scenes end back at the council (mash picks 装備), FIE_C/REN_C end
    on the idle map: their talk is earlier in `after.png`.
  - Session 4: PRESS steps `@COND` / `@+COND` (wait for RAM, optionally mashing circle; `docs/re/flow.md`), the
    disc-1 map tutorial scripted to its practice TACT battle: `tact_tut_menu` (command cross 情報/道具/移動/方術/退却 and
    the 情報, 道具, 方術 panels) and `tact_tut_defeat` (退却 -> 敗北 art). ZMAP prompt routine 0x8009B804 mapped.
  - Session 5: money = save +0x500 u16 (`save_layout.tsv` field `money`). With 9999 money: `menu_map_train` 練兵,
    `menu_map_scout` 偵察, `menu_map_attack` 攻撃, `menu_map_search` 探索, `menu_map_invite` 誘い. Real battles from
    攻撃 (held map cursor): `battle_n_move` (読み込み中 card, TACT, 移動 route screen), `battle_e_kaku` (対 card, KAKU
    duels, 消耗率/時間切れ/敗北), `game_over` (滅, 耶麻台国復興の夢はついえた). All 9 ok, shots read.
  - Session 6: E_00 sets v3.1/v3.2 itself on entry, so the old pokes never took (all 21 variants were identical).
    Variants now poke the inputs (queen ranking 0x80085CC8, v0.245), run 48,000 frames (story ~f35000, staff roll,
    clear-save screen), and `e_00_h*` nop the first four section calls (new POKE item `s0xOFF=HEX`, a script
    patch; `docs/re/flow.md`). Checked: variants diverge (queen art differs at the reveal, v3.2 ones right after
    the load). Map 道具一覧: save +0x830 (field `store`, 96 counts) -> `edit_store.mcd`, scene `menu_map_store`
    (names, counts, kinds, descriptions shown). Chapter cards: `a_00_0` shows 1999年5月 九州, 発掘現場, 九州総合大学
    考古学研究所; N0-N3 are council reports (no cards); the queen cards (こうして…火魅子に) are in `e_00_r*`. The
    vertical location cards (国府城, 同地下, 暗黒神殿, 狗根国, 征西都督府, 旧耶麻台国王都, 耶牟原城) are not yet mapped to a
    scene: phase 8 must find which scripts show them (all scripts are in the list).
  - Bug found and fixed: scenes with no card used the emulator's own `tools/pcsx/memcard1.mcd`; E_00's clear-save
    screen saved to it and every New Game scene then failed (intro not skipped). Restored from `blank.mcd`;
    warp.py now always passes a card (`tools/pcsx/memcard2.mcd`, blank, when the scene has none).
- **Cards (work/ is gitignored; rebuild):** `warp.py evmode7`, copy `work/qa/warp/evmode7/memcard1.mcd` to
  `work/saves/base_n0.mcd`, then from it with `tools/debug/save.py set base_n0.mcd OUT ...`:
  `edit_ok.mcd` = `--var 5=4660 --var 10=-3`; `edit_d3.mcd` = `--var 5=4660 --field disc=2`;
  `edit_items.mcd` = `--var 5=4660` plus `--byte 0x4CB+i=1` for i in 0..47 (all gifts);
  `edit_rich.mcd` = from `edit_ok.mcd`, `--field money=9999`; `edit_store.mcd` = from `edit_rich.mcd`,
  `--byte 0x830+i=1` for i in 0..95.
  - Session 7: re-ran the 57 scenes the memory kill left, then the E_00 variants, `load2` and the menu_map rows
    whose summary lines the kill had lost: all 241 ok (`--jobs 3`; `--jobs 6` ran out of host memory). Shots
    read: content in every new sheet; the dark final frames are omake fades and the "DISC 3 と交換" prompt.
    `evmode4` stalls the emulator at f10500-10800 on every run (after its sub-screen and council text show), so
    its scene ends at f10200 (`mkscenes.py`).
- **Phase 5 plan (session 9, still the scope):** engine spike: font/VWF decision (HMKKNJ.DAT, `docs/re/font.md`; the renderer already draws
  ASCII 20-3F single bytes and `13 xx` letters), text moved out of the EVE files (N0 is 58 KB with 16-bit jumps:
  see Phase 5 notes below), an inserter (`script/` -> `build.patches(disc)`: EVE re-encode with jump fix-up, binary
  strings rewritten via `refs`, pools keep their stride, every `copies` path written), then the marker build (every
  line `[id]`) and the width gate (`boxes.py`). Translation memory for phase 6: 37,827 lines hold ~16k unique
  strings; key reuse by id, not by jp (`pipeline.md` §Repo layout).
  Debug strings in the binaries (兵士0 ID.., 恋愛候補人数.., KAKU half-width ｺﾝﾎﾞ..) are extracted: decide in the marker
  build which ones are reachable and mark the rest `status: debug`.
- **Moved to phase 8 (more coverage; add the scenes when a sheet needs them):**
  1. Ring 移動 and 編成 still stay on the ring with `edit_rich` (9999 money). 編成 likely needs 2+ generals in the
     castle (army table 0x80053778, 36 x 0x38, from save +0x5C0, 16 bytes each; byte 1 = castle?); 移動 may need
     an owned neighbour castle (castle table 0x800559F0, 12 bytes each, from save +0x512, 6 bytes each). 鍛冶/祈導
     (special castles) too. Also take 偵察/攻撃 past the prompt for 偵察's result screen (hold the cursor as in
     `battle_*`). Leads: 移動 asks どの軍団を移動しますか？ (needs a formed 軍団); `%sを編成してください` prompts;
     ring label pointers at ZMAP 0x800BE258, prompt pointers at 0x800C9518.. (no direct code xrefs: tables).
  2. TACT: a 方術 cast and the 情報/道具 panels in a real battle (`battle_n_move` reaches the command cross; the
     `battle_e_kaku` route's 方術 press moved the cursor instead: the cross needs the unit selected first). A KAKU
     win screen (勝利?): poke the enemy's KAKU HP or let a stronger general fight.
  `--state` regen of `work/states/` is not usable: PCSX-Redux freezes on CD reads after a state load
  (`docs/skill-gotchas.md`); QA stays on cold-boot scenes.
- Phase 5 notes (from phase 1): `EVENT1/N0.EVE` is 58,160 bytes with 16-bit jumps, so English text must move out of
  the EVE files or jumps widen; VLZ/DVE encoders are needed for name plates/cards/UI art; free-space gaps EVENT
  0x800D99D0 and ZMAP 0x800D4FC8 need a trap-fill test; odd-address strings in `text.md`.
- **Open bugs:**
  1. **Session 51: no longer reproduces without the debugger.** On the current build evmode1 runs to f11500
     (plain) and f13000 (`--mash 45`) and rests on 以上で報告を終了します / "That concludes the report." exactly like
     the original with the same settings (runs `evm_s51c`, `evm_s51m`, `evm_s51mo`); castle names, the advice
     format table 0x80091A04 and buffer 0x800D5760 are intact in RAM dumps. Left: `n0_2 --build --debugger` still
     stops at f10200 right after the talisman line ("new talismans this week: 3.", run `n02_s51d`) where the original
     under the debugger passes f10600 (`n02_s51o`); the patched digit store 0x8009EC1C matches the original's shape
     and the word before the castle table (0x80091C98) is unchanged. Next lead: `probe_trace.lua` on 0x8009EC1C ..
     0x8009F12C under `--debugger`. Old notes:
     **evmode1 freezes at f10513 in the build** (marker and normal; the original runs to 13000 with 3 mash
     timings). In the build the council report shows the advisor's attack advice (EVENT@8009164C, `E2.` marker,
     f9900-10200) where the original shows none: the advice is random (EVENT 0x8009EFB0: rand()%100 < 20 per
     general, so the longer N0 load shifts the RNG), then `以上で報告を終了します` (N0@03332, f10500), and from
     ~f10455 the op handler 0x8009E870 (sub-op switch, table 0x80091E00) calls the advice sprintf (0x8009F12C:
     buf 0x800D5760, fmt = table 0x80091A04[3*(advisor-1)+rand%3], arg = castle names 0x80091C9C[fp-1]) every
     frame; the output runs away through the heap and the emulator stops. Unknown: whether the original freezes
     too once it rolls the advice (find a seed/timing that shows it, or poke the rand compare), or what makes the
     build re-enter the advice every frame (a breakpoint at 0x8009F12C under `--debugger` never fired before the
     warp's timeout). Until then the evmode1 probe runs to f10450. Likely the same: `n0_2` (disc 3 N0) under
     `--debugger` stops at f10200 right after an advice box (session 27); it runs to the end without the debugger.
     Must be fixed (or shown to be the original's behaviour) before phase 8 QA of the N0 council reports.
  2. (fixed session 48: overlay-table word repointed as a TACT text ref; see Session 48.)
  3. (fixed session 50: the VLZ encoder dropped the UAD sprite-rect table; see Session 50.)
- **Waiting on the user:**
  - Non-blocking (session 53, resolved by the user's "Continue"): Claude Code kills *background* emulator runs
    when host memory is low (~4.5 GB of 15.8 GB free). Run tours in the foreground in batches that finish within
    10 minutes; a batch that overruns is moved to the background and may be killed. Starting Claude Code with
    `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1` in its environment turns the reaping off.
  - Non-blocking (defaults taken, session 38): save slot keeps "C%02d" for the castle count (the save header holds
    21 bytes; "Castles" needs 26 and a save-format change); TACT camera panel keeps "Tri, Square" for △・□;
    Biwajima battle maps are "Biwajima Out 1".."6" / "Biwajima Inner" (16-cell "Outer Biwajima 1" hits PUSH START).
  - Non-blocking (default taken, D5): keep as art the 火魅子伝 title logo, publisher logos, costume emblems (天) and
    diegetic scenery signs; translate every other image with text.
  - armips v0.11.0 is installed in `tools/armips/` (Windows `tar -xf` unpacks its BCJ2 7z; no 7-Zip needed).
