# Game flow, overlays and warp hooks

Used by the debug tool (`tools/debug/warp.lua`, `warp.py`, `scenes.tsv`).

## Main loop (EXE)

- **verified** `main` (0x80012EF8..0x80013158): init, then forever: `n = s16 0x800608E0`; if n == -1 run the
  leftover **debug overlay menu** 0x80012D80 (lists the overlay table, d-pad picks, gp+0x7DA = choice); else load
  overlay n (0x80018CD8 size, malloc, 0x80018D14 load + call its entry) and loop. First value 6 (OPENING).
- **verified** Overlay table 0x800528A8 (`name[32] + entry`): 0 EVENT, 1 ZMAP, 2 EVENT, 3 TACT, 4 KAKU, 5 EVENT,
  6 OPENING, 7 STAFF. All load at 0x800911B0.
- Save load (EXE 0x8001315C) copies a save image back into the globals: `+0` overlay index -> 0x800608E0,
  `+6` -> 0x80060118, `+8..+0x208` -> 0x80085E60, then per-character tables (0x80086680 15x23 bytes from +0x208,
  0x80085DE8 15x8 from +0x361, 0x80085CC8 15x12 from +0x3DC, ...). Layout for `save.py`: not yet mapped.

## Globals

| Address | Size | Meaning |
|---|---|---|
| 0x800608E0 | s16 | next overlay index (above) |
| 0x800608AC | s8 | disc in the drive, 0-2 (read at OPENING start, EXE 0x80024F48) |
| 0x80060118 | u8 | disc the story needs = EVENT folder number (`\EVENT%d`); the EXE CD check 0x80025B3C asks for a disc swap when it differs from 0x800608AC |
| 0x80060119 | u8 | EVENT.BIN mode (below) |
| 0x80085D80 | char[] | EVE name EVENT.BIN loads on entry, e.g. `\A_00.EVE` |
| 0x800911CC | char[] | (EVENT.BIN) next EVE name for mode 6 (script chains to script) |
| 0x800BAE88 | u32 | (EVENT.BIN) pointer to the loaded EVE file (0x10000 buffer) |

## OPENING (title)

- **verified** Discs 2 and 3 boot to a load-game screen only: OPENING tests 0x800608AC != 0. New Game (disc 1)
  copies `\A_00.EVE` into 0x80085D80, sets 0x800608E0 = 0 and returns (frame ~9,279 of `tools/routes/newgame.txt`).
  Other names it can set: `\B_00.EVE`, `\OMAKE.EVE` (bonus menu), `\N1.EVE`.

## EVENT.BIN

- **verified** Entry 0x80093600: heap at 0x800DD000; if 0x80085D80 is non-empty, sprintf
  `\EVENT%d%s` (0x80060118, 0x80085D80) and load it. Then loop on mode 0x80060119 (jump table 0x800911D0):
  0 run script (0x800933C8), 1 0x80094B00, 2-5 sub-screens (0x800AD0A8, 0x800AF294, 0x800B0424, 0x800B3554),
  6 load the script named at 0x800911CC and continue, 7 0x800B380C, >= 8 free buffers and return to main.
- ZMAP.BIN sets the next EVENT script itself: `\E_00.EVE`, `\N0.EVE`, `\CHR_%02d.EVE` (0x800A1A24 switch on
  0x800D121D), and loads `B_%02d`, `C_%02d`, `FIE_C_%02d`, `TANSAKU`, `ZMAP1` into its own buffer to run them.

## ZMAP.BIN (world map)

- **verified** State word 0x800C8AE8: 3 = map idle (input), 0x17 = faction card waiting for a button (disc 3 start),
  8 = run the loaded script, 0x1A/1/0x16 = map setup. 0x800C8AF0 sub-state, 0x800D121E script kind (1 battle
  event, 2 field talk), 0x800D121F field-talk character number, 0x800D190C pointer to the 0x18000 script buffer.
- **verified** Battle events (0x8009D0A0): if `var[0x80060A00] & 2`, sprintf `\EVENT%d\B_%02d.EVE` (stage < 14,
  else `C_%02d`) with stage = u8 0x80060A00, read it into the buffer, then 0x800BE21F = 1, state 8, u16 0x80086460
  (var 3.0) = 1, 0x800D121E = 1, 0x800C8AF0 = 1, 0x800C8AEC = 0xD.
- **verified** Field talk (0x8009EFC0): `\EVENT%d\FIE_C_%02d.EVE` (character n), read, poll, then 0x800C8AF4 = 0,
  state 8, 0x800D121E = 2, 0x800C8AF0 = 3.

## EVE variables

- **verified** (EXE 0x8002CCC4) token 0x11+B, index i -> s16 at `0x80085E60 + B*0x200 + i*2`. var 3.1 (0x80086462)
  is the turn counter most talk scripts branch on (`tools/debug/evevars.py` lists each file's tests): FIE_C_nn has a
  talk per turn from 4 up, and with the New Game value it ends at once; CHR_ tests 6+, REN_C_ 0+ with 3.2.

## Warp (`tools/debug/warp.lua`)

- **verified** Boot the scene's disc, hold 0x800608AC = 0 while OPENING runs (so discs 2-3 offer New Game), run
  `newgame.txt`; on the frame 0x800608E0 goes 6 -> 0, write the EVE name to 0x80085D80, the folder to 0x80060118
  and 0x800608AC (the files then load from the booted disc: no disc swap). `EVENT1/N0` from disc 2 shows its first
  box ~300 frames later. Swapping discs with `PCSX.CDRom.setIso` instead hung the emulator (mid-load) or stopped
  the title accepting New Game (at the title); not needed.
- **verified** (session 74) A warped scene runs on bare New Game memory: no heroine has joined (byte +0x28 of
  records 1-6 at 0x80053778 = 0xFF). N0's council-end "next target" proposal then picks advisor 0 and sprintf gets
  a stack word as its format (EVENT 0x8009F12C, no guard in the game) and PCSX pauses. The proposal is op FA's
  case 2, reached by `FA 8` (only disc 2's N0 has it); the N0 scenes now poke 0x800537D8=0 (heroine 1 joined,
  `mkscenes.py` FAMILY). `tools/lua/probe_freeze.lua` (--debugger) logs any such pause with registers and RAM.
- **verified** Overlay warp: write the overlay index to 0x800608E0 on the same frame instead (STAFF 7, ZMAP 1,
  TACT 3, KAKU 4, OPENING 6 all come up with default data: staff roll, map, a tactics battle, a duel).
- **verified** ZMAP-run scripts (B_, C_, FIE_C_, TANSAKU): warp to ZMAP, wait for state 3 held 30 frames, copy the
  file from the host into the buffer at *0x800D190C and set the state its loader sets (above). Under EVENT.BIN the
  same files run to a black screen: they need ZMAP's display.
- POKE items `vB.I=V` set EVE variables at the warp and again at the ZMAP injection (ZMAP init resets some).
  A script may overwrite a variable on entry: poke its source instead (E_00 sets v3.1 from op F6 and v3.2 from
  v0.245). `s0xOFF=HEX` items patch the EVE script in RAM on the frame the load proof holds, before its first op:
  the `e_00_h*` scenes nop E_00's first four section calls (`07 J` -> `08 08 08`) to start at the v3.2 section.
- **verified** E_00 (ending) is ten section calls (0x1A..0x37): 1 prologue, 2-3 the queen (v3.1, 1-6), 4, 5 who
  stays with 九峪 (v3.2, 0-15, and v3.1), 6, 7-10 epilogues (v3.1, v3.2, v3.0). With the 40-frame mash the story ends
  ~f35000, the staff roll runs to ~f42000, then the clear-save screen.
- **verified** Disc 1 (folder 0): ZMAP loads and runs `ZMAP1` itself at once (the prologue on the map, then a
  map tutorial that asks for a unit move, ~f18600) and never reaches state 3; warp.lua checks the buffer instead.
- **verified** EVENT.BIN modes (scenes `evmode1..7`, poke 0x80060119): 1 council talk, 2 equipment (外す), 3 a
  formation screen, 4 hangs, 5 gifts (贈り物), 7 save screen (writes the card).
- **verified** The overlay warp to ZMAP (`zmap2`, `zmap3`) shows the map but ignores input (pad reaches RAM).
  For a live map, load a save and leave the council: scene `menu_end` (council 終了 -> map; circle on the cursor
  selects a castle). Council hub after a load: 装備 / 贈り物 / 心鏡 / 記録 / 終了 (`menu_*` scenes).
- **verified** Live map controls (`menu_map*` scenes): Start opens the map menu ターン終了 / 記録 / 道具一覧
  (end turn: confirm, advisor talk, next council; save: confirm, slot list; items: list box). Left from the start
  position puts the cursor on 国府城 (name plate); circle there opens the command ring 移動 練兵 偵察 攻撃 探索 情報
  編成 誘い (right/down rotate it, cross closes). A ring command takes circle only after the ring settles (~150
  frames; a 30-frame hold also works). With the early `edit_ok` save only 情報 opens (unit list -> unit detail ->
  roster panel); the other seven stay on the ring (they need money, troops or a target: not yet found).
- **verified** Title menu (disc 1, `title_menu`): Start on the logo, then up/down cycle one line: new game /
  continue / vibration / sound (English in the original). The OPENING overlay warp (`title`) plays the intro
  instead (vertical credits, picture cards), so title scenes boot cold (`tools/routes/title.txt`, warp.lua TITLEAT).
- **verified** OMAKE: the bonus menu `OMAKE.EVE` is on disc 1; on discs 2-3 (`omake_1`, `omake_2`) it shows only the
  "DISC 1 と交換してください" prompt (graphics text). `OMAKE_07`.. show their pictures and text, then ask for DISC 3
  when they hand back to the menu. The swap check probes `\DISK%d.;1` files (EXE strings at 0x80010025..).
- **verified** ZMAP prompt line: 0x8009B804(n) shows prompt n (pointer table 0x800C9530: 0 移動先を指定, 1 どの軍団を
  移動, 2 攻撃先, 3 どの軍団が攻撃, ... 0x13 偵察先), sets u32 0x800BE288 = 1 and u32 0x800D0AE8 = n. Callers pass
  their own n (24 call sites); one of them is a 14-way jump table on s16 0x800C8AF4 at 0x800A5C3C (table 0x80091D48),
  probably the ring command states (unverified).
- **verified** Disc 1 map tutorial (`ZMAP1`, New Game data): after the prologue it shows prompt 0 (move destination)
  with the cursor on 隠れ里; the right-hand node is 14 frames right + 19 up of it. Circle there -> talk -> the practice
  TACT battle 練習面 (overlay 3; "PUSH START BUTTON", then Start). Circle on the unit opens the command cross 情報 (up)
  道具 (left) 移動 (centre) 方術 (right) 退却 (down). 退却 -> confirm (left = はい) -> 敗北 art -> map talk -> the
  tutorial starts over at prompt 0. Winning the practice battle is what leads on (not yet scripted).
- **verified** Real battles (`battle_*`, `game_over`, card `edit_rich.mcd`): ring 攻撃 shows prompt 2 (攻撃先); the
  map cursor is free-moving (a 6-frame tap barely moves it), so hold it: 20 up = the north castle, 30 right + 10 up
  = the east one; circle through the confirms -> 読み込み中 card -> TACT (prompt 28 logged), "PUSH START BUTTON".
  In the east battle the units meet (対 card with name banners) and KAKU duels run (消耗率, 時間切れ, 敗北); with no
  input every duel is lost and the game ends: 滅 / 耶麻台国復興の夢はついえた (the game-over screen, ~f26000).
- **verified** Battle generals (session 22): ZMAP/EXE fill the battle table 0x80086828 (0x58 per general) from the
  army table 0x80053778 (0x38 per general) when the attack starts, via EXE 0x80029828: 方術 abilities from army
  +0x1F..0x21 (ids into TCCMN's 37 records; each id gives a run of up to `count` higher grades while level +0x25 >=
  the grade's level, table 0x80055EE8 [min level, count]) and duel spells from +0x22..0x24 (EXE table 0x800562E8,
  12-byte records, +4 u16 level). General 0 (九峪) gets none unless v0.70 == 3. TACT copies them into its unit
  (0x800C6C70, 0x26C each; +0x54 ability ids, +0x58 uses). The cross greys 方術 unless the uses sum > 0, 道具 unless
  the army's item count 0x800BD11C > 0. A route gives a general abilities with the hold step at its start, e.g.
  `!v0.70=3,0x80053797=0,0x80053798=12,0x80053799=24,0x8005379D=40` (scene battle_n_move: 方術 list in
  `m5_tactskill`); poked after the battle starts it is too late.
- PRESS (scene column `press`): a route warp.lua plays once the scene is ready, with a shot `pNN.png` after each
  step; load scenes (no eve, no ovl) boot `tools/routes/loadgame.txt` with the scene's card (`sav` column).
  A step `@COND` (items as POKE, e.g. `@0x800608E0=3`) waits until COND has held 30 frames; `@+COND` also presses
  circle every 40 frames meanwhile (talk between two prompts). The log has `press wait fN step K COND`.
  A step `!ITEMS` (POKE items) pokes them on every frame from then to the end of the run (log `press hold`);
  `*ITEMS` pokes them once (log `press poke`), e.g. `*0x800BCDB4=1` in a running battle = victory (session 23).

## Text coverage (`tools/cover.py`, `tools/lua/probe_cover.lua`)

The readers (tools/asm/text.asm) copy each op-85 line into a line buffer (interpreter 1 0x8002D4A4, interpreter 2
0x8002E47C) that holds it while it types and waits, so a per-frame probe sees every line without `--debugger`.
The key is `h*31 + byte mod 2^32` over the buffer bytes (= `insert.eve_line_bytes`), so it ignores where the bank
put the line; identical lines share a key. Session 60: the 282-scene tour with the probe showed 4,777 / 37,827
lines (the scenes stop after ~3000 frames of script and take one branch per run). Choices (op 87/C0) and printf
are not in the line buffers and not in `strings.tsv`.

**Line walker** (`tools/lua/probe_walk.lua`, driven by `tools/cover.py walk`): DWELL frames after each new line it
sets the interpreter's script pointer to the next op-85 start whose key is not in SEEN (`cover.py seen`, rebuilt at
the start of every `walk`), so one run per EVE file shows every line it has; ~80-85 frames a line (council N-files
~140). `cover.py walk` runs one warp per file with unseen lines (`work/qa/cover/walk_<folder>_<file>`, skipped once
the dir exists), `--jobs 3`, until `--budget` frames are started; `cover.py walks` summarises the runs (`NOFILE`, no
`end`, `text 0` = a run to fix). Session 61: 4,777 -> 35,623 lines. Findings:
- A head the warp patched (`s0x..` pokes, e_00_h*) matches no signature: the probe then tries every file's targets.
- FIE_C_nn at turn 5 ends at once when the file has no turn-5 talk (07, 09-12: evevars.py), the map goes idle and the
  pointer writes never run (re-arming ZMAP state 8 did not help); `cover.WALK_POKE` starts them at v3.1=4. Turn 6
  of FIE_C_07 hands over to CHR_07 under EVENT.BIN instead. FIE_C_10 at turn 4 also handed over (20 lines, 0 jumps).
- N3 returns to the map at once (no line, even unwalked): its first op tests v0.94 == 1 (then v0.60, v0.61, v0.50).
- Some lines hang the interpreter when jumped to (N0 675 and 116): every later jump stalls with an empty box, so
  a run "walks" to the end showing nothing. The probe now stops after 3 empty jumps in a row with `WALKSTUCK <file>
  <key>` (the first one's line) and ends the run; `cover.py walk` gathers those keys into `work/qa/cover/skip.txt`
  (SKIP) so later runs never jump there, and `--again` runs a file once more into `walk_<file>.rN` beside the old
  dirs (every `walk_*/log.txt` counts). Loop `--again` on a file until a run ends without WALKSTUCK.
- `WALKFILE EVENT1/B_08.EVE` on a stale buffer before the warp is a false match (its few targets fit leftover RAM).
- Session 66, the last 1,408 lines. FIE_C_10 (both copies) and EVENT2 C_14/C_15 end before their first line: FIE_C_10's
  head runs `97 00` and ZMAP hands over to CHR_10 under EVENT.BIN 4 frames after the load (0x800D121D = 3, state 2),
  at every turn tried (4, 6, 7, 8, 12). probe_walk `EARLY=1` (cover.WALK_EARLY) jumps on the frame after the file is
  recognised, before that op runs: all lines walk. B_00's 40 lines (villains' council) and EVENT2 C_00's 72 are
  its EVENT.BIN branch (OPENING can name `\B_00.EVE`): scenes `b_00_1ev`, `c_00_2ev` show them unwalked. A line
  that hangs the interpreter when jumped to (N0 AF4B2BC7) shows when the walker jumps to a line a few before it with
  a SEEN file that leaves those out and `DWELL=2000`, so the script reaches it on its own. A pcsx run can stay alive
  after its last frame (EVENT2/N0, 10 min): its log is complete, kill it. Result: 37,825 / 37,827 shown, 2 empty
  strings waived (docs/text_unshown.tsv).

**Choices (session 67).** `cover.py strings` also lists the 500 choice entries (op 87, op C0 `.0 .1 .2`); their
key is the h*31 hash over the built op's bytes (`cover.choice_ops`, offsets from `insert.rebuild_eve`'s
`info["newpos"]`), so an op C0's three entries share one key, and so do identical ops in EVENT1/EVENT2/OMAKE copies.
`cover.py targets` adds `C <start> <end> <key>` per choice op; probe_walk jumps to an unseen one like a line and logs
`TEXT <key> .. choice` when the script pointer leaves the op's start (`CDWELL`, 60 frames, then on). How the ops run
(`tools/lua/probe_opwait.lua` logs every pointer change): op 87 waits at its own start until the pick; op C0 does
not wait: in one frame the interpreter runs `13 .. C0 .. 05 .. 90` and waits at the next op (`06`) with the plates
up (CHR_10 +2CA, plates at f10060 of the walk, shot checked). C0 plates draw only in a field scene: OMAKE_10 runs the
same op over its CG with no plates, so `cover.py walk` sorts OMAKE_ files last and the CHR_ run claims the shared keys.
Printf (op F5) is TTY-only (session 12) and not in strings.tsv. Result: 38,325 / 38,327, 0 failing.
`tools/lua/probe_scriptptrs.lua` lists every RAM word pointing into the script buffer at one frame (found nothing for
C0: it keeps no pointer).

**Bin strings (session 68, `tools/bincover.py`).** The 1,870 EXE/overlay strings (script/bin) are checked apart from
event lines: `bincover.py starts` writes the normal build's string starts (relocated ones at their new address, from
`insert.bin_patches`' plan) for `probe_strings.lua` (`--debugger`, tours under `--root binprobe`); `report` credits a
logged read only when its 6 bytes match the string's bytes in the build that ran (marker heads for the phase-5
marker logs in `work/qa/warp` and `work/qa/probe_logs_s23`, English heads for binprobe), plus the probe rows (`ra=`)
of docs/bin_groups.tsv, whose logs were partly overwritten. Result: **170 shown**. The other 1,700 are waived in
`docs/bin_unshown.tsv`, generated by `bincover.py waive` from docs/bin_groups.tsv: tty/debug/nontext groups never
draw; the rest are table/range/hand members of a box whose code a probe saw draw other members (the reason gives the
group's shown count). 15 groups have **0 shown** and rest on code/table evidence only (TCCMN-held tact_map/tact_skill
are read from copies, so the start-address probe never fires on them; spell lists, tact_msg/popup/result/confirm,
memcard_msg, save_slot, council_help, map_spell*). More debugger tours (kaku, zmap2, evmode3: 7.5 min) added none.
