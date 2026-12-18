# Himiko-den: Renge English translation

Unofficial English fan translation of **Himiko-den: Renge** (火魅子伝 恋解; PlayStation, 3 discs, Hakuhodo, 1999):
the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
or memory card helps most.

## Screenshots

<p>
  <img src="docs/screenshots/1_dialogue.png" alt="Dialogue" width="49%">
  <img src="docs/screenshots/2_choice.png" alt="Choice" width="49%">
  <img src="docs/screenshots/3_castle_menu.png" alt="Castle menu" width="49%">
  <img src="docs/screenshots/4_army_info.png" alt="Army info" width="49%">
</p>

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (every event script, choices) | Translated |
| Menus, items, battle and map system text | Translated |
| Graphics with text (name plates, cards, banners, map and battle HUD, location cards) | Translated; the 火魅子伝 title logo, publisher logos, the 天 emblem and the 侍 timer badge stay as art |
| Credits roll | Translated (staff readings are best guesses where no published romanisation was found) |
| Movies (FMV): spoken lines | English subtitles burned into the video (9 movies, 89 lines) |
| Voice acting, songs | Japanese audio (songs not subtitled) |
| Opening disclaimer card | Left in Japanese (never shown in play) |

Known issues: the console's own memory card manager shows save titles in Japanese (the BIOS reads Shift-JIS only,
decision D27); saves written by the Japanese game show their Japanese slot titles until saved again; see
[Issues](../../issues) for anything else.

## Supported dump

The build and the patches need exactly this dump (Redump-style names; disc 1 has two CD-DA tracks):

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Himiko-den - Renge (Japan) (Disc 1) (Track 1).bin | 440,745,984 | 85b1c702 | fb5d1578e88854c2d1aea0e6197fe0a2 | 42ea331f3604514e7ac11274dc18c58fccee5e84 |
| Himiko-den - Renge (Japan) (Disc 1) (Track 2).bin | 4,925,088 | 38e207ff | e1935c84702194195036299ed26420bf | 55414b9460c4906e606250b0d54dc547511791ae |
| Himiko-den - Renge (Japan) (Disc 1) (Track 3).bin | 58,560,096 | c6ae2042 | 99239b23d7735490f5c6ec95653008d9 | b932a4e72c8fdf2ea81662f197ca3e84fd37e255 |
| Himiko-den - Renge (Japan) (Disc 2).bin | 691,276,320 | cb716c1b | ed968e722d01e00b55124e1e68ca54ee | 4e546ef4dd071d64a4ab159594372d34c355e4c3 |
| Himiko-den - Renge (Japan) (Disc 3).bin | 715,269,072 | 05f1d77d | 827e09171a024ca92b39e21f40794c7a | 23a585d77e9f7e7d7c2ec43b69aa488c3024846f |

Tested in PCSX-Redux with the SCPH-5500 BIOS. Start from a cold boot.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched discs

Needs Python 3.12+, Windows (the disc tools in `tools/` are Windows builds) and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/himiko-den-renge-en
cd himiko-den-renge-en
# copy your dump (the five .bin files above and their .cue files) to: rom/
#   the build refuses any other dump, see rom.sha1
python -X utf8 build.py                                # -> build/Himiko-den - Renge (Japan) (Disc N).cue/.bin
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Hakuhodo's and is included only so
the translation can be checked against it. Himiko-den: Renge is (c) Hakuhodo; this project is not affiliated with
them. Do not share patched disc images.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
