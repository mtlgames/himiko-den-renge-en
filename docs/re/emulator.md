# Emulator facts for this game (PCSX-Redux, headless via emu.py)

- **verified** Cold boot (SCPH-5500 BIOS) shows a "now loading" card, publisher logos (博報堂 / アミューズ / RED), a
  vertical-text attract intro, then the opening FMV and the title (火魅子伝 恋解 roundel). `tools/routes/boot.txt`.
- **verified** A Start press during the attract skips to the logo/title. On the title, Start then circle starts a
  game, which shows a vertical 読み込み中 card (graphics text) (`work/qa/title_menu`, from `work/states/title.sstate`
  = frame 9000 of `work/qa/newgame`).
- **verified, blocking phase 2** After that card the emulation nearly stops: a 6000-frame run reached frame 400 in
  560 s (`work/qa/firstdlg`); the 1,400-frame title run took over 300 s. Suspect the voice/XA or CD-read wait with
  SPU muted at 8x (skill gotcha "voiced games can hang headless waiting on the XA/SPU voice"). Next steps: retry with
  `--debugger` off/on, SPU unmuted or speed 1, a cold boot instead of a state (the title state was taken right
  after the FMV, which the skill warns can hang), and if it persists build a QA variant that skips the voice wait.
- Title state caveat: `work/states/title.sstate` was taken at frame 9000 right after the opening FMV; regenerate it on
  a quiet title screen.
- The intro also re-runs on its own if the title is left idle (attract loop).
