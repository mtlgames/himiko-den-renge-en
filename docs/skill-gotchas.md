# Skill gotchas

One line per gotcha: the reference file it belongs in, then the fact.

- SKILL.md Step 0: in an Orca-dispatched worker the plugin's skill was not registered (`Skill` tool: unknown skill) and its guard hook did not run; the canary passed until the `hooks` block was added to `.claude/settings.json` with the marketplace path.
- setup.md: armips v0.11.0 Windows release is a 7z using BCJ2, which py7zr cannot extract; needs 7-Zip (not installed on this machine).
- platform-ps1.md: Himiko-den Renge mixes 1-byte kana (0x51=あ, gojūon) with Shift-JIS kanji, so a plain SJIS scan of its event scripts finds only kanji fragments; require mixed decoding when surveying.
- emulator-qa.md (PCSX-Redux): this voiced game nearly stalls headless right after New Game (400 frames in 560 s); see docs/re/emulator.md. **Correction:** the stall came from a savestate taken just after the opening FMV (the known "state during FMV" gotcha), not from voice/XA; a cold-boot route plays at full speed.
- platform-ps1.md: the suggested `tools/re.py` name shadows Python's stdlib `re` (argparse imports it, so the script dies at import). Name it `tools/recon.py` or similar.
- pipeline.md §Recon (PS1 bytecode): finding the script interpreter by xref of the byte->SJIS kana table worked well: the table sat right after the low-op jump table, and the reader helpers (s8/s16/expr/string) gave each op's argument list by scanning handler `jal`s; a whole-corpus parse with "jumps land on op starts" then fixed the few handlers with branchy reads.
