# Himiko-den: Renge (PlayStation, 3 discs) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; `$SKILL` = the directory holding its SKILL.md, printed by `python tools/skill.py`). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/<disc>.bin/.cue (checks the dump against `rom.sha1` first) (phase 3+)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; `git config core.hooksPath tools/hooks` once per clone)
- Smoke:    `python -X utf8 $SKILL/scripts/emu.py "build/Himiko-den - Renge (Japan) (Disc 1).cue" --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 tools/debug/warp.py <scene>.. | --all [--jobs 6] [--build] [--state]` -> `work/qa/warp/<scene>/` (shots, `after.png`), `summary.tsv`; scenes: `tools/debug/scenes.tsv` (regenerate: `tools/debug/mkscenes.py`; how it works: `docs/re/flow.md`). Never ask the user to play to a scene.
- Extract:  `python -X utf8 tools/extract.py dump|check` -> `script/` (dump writes missing files only; check = roundtrip + coverage + JSON matches discs, also run by Check). Format: `docs/text-format.md`
- Release:  `python -X utf8 tools/release.py` (xdelta per .bin + verify; never publish without the user) (phase 9)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original discs: `rom/` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Disc 1 has 2 CD-DA tracks; discs 2-3 are single-track.
- Emulator: PCSX-Redux in `tools/pcsx/` (dev-win-x64 build from distrib.app manifest, via `$SKILL/scripts/fetch_emu.py pcsx`; gitignored). BIOS: `tools/bios/scph5500.bin` (`fetch_emu.py psx-bios`). Japanese game: confirm = circle (`--mash-key circle`).
- Disc tools: `tools/mkpsxiso/mkpsxiso-2.30-win64/{dumpsxiso,mkpsxiso}.exe` (v2.30), `tools/xdelta/xdelta3-3.1.0-x86_64.exe`. `tools/armips/armips.exe` (v0.11.0; its BCJ2 7z unpacks with Windows `tar -xf`). Engine patches: `tools/asm/*.asm`, inserter `tools/insert.py` (`docs/re/engine.md`).
- Build modes: `build.py --marker` (every event line `[id] filler`), `--qa 'ID=text'` (override lines), `--verify` (identity). Warp a build with `warp.py SCENE --build`; probes in `tools/lua/` need `--debugger`.
- Screenshots: proof shots cited in notes go to `work/qa/shots/` (gitignored); `docs/screenshots/` holds only the 4 project-page images.
- Savestates: `work/states/`. Text: `script/eve/` (event scripts), `script/bin/` (EXE/overlay strings, `noise.tsv` waivers); codecs `tools/codec.py`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Gotchas: see `docs/re/README.md` and `docs/skill-gotchas.md`.

## Status
`docs/status.md`: done, next, open bugs. Update it at the end of every session.
