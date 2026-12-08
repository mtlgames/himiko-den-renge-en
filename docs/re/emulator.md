# Emulator facts for this game (PCSX-Redux, headless via emu.py)

- **verified** Cold boot (SCPH-5500 BIOS): "now loading" card, publisher logos (博報堂 / アミューズ / RED), a long
  vertical-text attract intro (runs past frame 7,200 if left alone), logos, then the title roundel; left idle the
  title plays the opening FMV and loops back to the intro.
- **verified** `tools/routes/newgame.txt` goes from a cold boot to the first dialogue box of the prologue (box on screen
  from ~frame 9,800; 10,200 frames take ~23 s). Start skips the intro; on the title, Start then circle starts a game
  (vertical 読み込み中 card, then the dig-site scene). Timings shift a little between runs, so the route has slack.
- **verified, fixed** The "stall after New Game" from the first session was the savestate, not the game: the old
  `title.sstate` was taken right after the opening FMV (deleted). A cold boot through the same presses plays on at
  full speed, and `work/states/dlg1.sstate` (frame 10,200, first box "おじいちゃん") loads and advances normally
  (1,200 frames in 3.5 s with `--mash 50 --mash-key circle`).
- Regenerate states with: `emu.py <disc 1 cue> --out work/qa/dlg1 --route tools/routes/newgame.txt --frames 10200
  --state-out work/states/dlg1.sstate`.
- The first scene: dialogue box bottom right (name plate left, e.g. 日魅子), horizontal text, location card 発掘現場
  drawn as graphics; then a 九州 university map and building cards with graphic captions.
