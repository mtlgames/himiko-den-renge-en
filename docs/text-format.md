# Text format (`script/`)

Made by `python -X utf8 tools/extract.py dump` (writes only missing files; `--force` overwrites and clears `en`).
`tools/extract.py check` (and `tests/test_extract.py`, run by the pre-commit check) fails when a `jp` field no longer
matches the discs, an id is missing or extra, an entry does not re-encode to its original bytes, or a Japanese run
in the EXE/overlays is neither extracted nor waived in `script/bin/noise.tsv`.

JSON, `indent=1`, UTF-8. Never edit `jp`, `id`, `wide`, `refs` or `max`; translators fill `en` (and may add `notes`).

## `script/eve/<EVENTn>/<NAME>.json`: event scripts (145 files, 38,357 entries)

One file per unique script content. `copies` lists every disc path with the same bytes (the 18 `OMAKE*` files are
on all three discs, in `EVENT0` and again in `EVENT1`/`EVENT2`; `EVENT1/N2` == `EVENT2/N2`): insert writes the same
bytes to every copy.

```json
{"file": "EVENT1/N0.EVE", "sha1": "...", "copies": ["disc2/EVENT1/N0.EVE"], "lines": [
 {"id": "EVENT1/N0@00011", "kind": "line", "jp": "……九峪……\nおいら……\n力が……出なくなってきた……{wait}", "en": "",
  "spk": "35:01B7"}]}
```

- `id`: `<dir>/<name>@<offset of the op in the original file, hex>`; C0's three choices add `.0 .1 .2`.
- `kind`: `line` (op 85 dialogue/narration, 37,827), `choice` (op 87: all options in one entry, one per line;
  op C0: one entry each; 500), `printf` (op F5, OMAKE horse race: `%と` is the raw ASCII `%d` read as kana, keep the
  format bytes; 30). **verified** (EVENT handler 0x800A3268: strcpy, strcat, printf): printf goes to the TTY, the
  player never sees it; leave `en` empty.
- `jp`: `\n` = new line (0x0D), `{wait}` = end of box, wait for a button (0x15), `{12}` (pad icon?) and `{09}` rare
  controls, ASCII `!?() ` are the renderer's single-byte glyphs, letters are `13 xx` escapes (`DISC`). See
  `tools/codec.py` and `docs/re/eve.md`.
- `wide`: character indices written as Shift-JIS pairs where a one-byte table code exists (only for the exact
  roundtrip; English ignores it).
- `spk`: arguments of the last `8D` (speaker/portrait) op before the line, `b:hhhh`.

## `script/bin/<NAME>.json`: EXE and overlay strings (1,796 entries)

`EXE` (SLPS_018.90, identical on all discs), `EVENT`, `ZMAP`, `TACT`, `KAKU` (overlays, identical on all discs, load
at 0x800911B0), `GRED` (developer editor, `status: unused`), `OPENING` (none). Plain Shift-JIS C strings.

```json
{"id": "ZMAP@80092AB8", "jp": "耶牟原城を攻めてよろしいですか？ {12}はい {13}いいえ", "en": "", "max": 48,
 "refs": ["ptr@800C9574"]}
```

- `id`: `<NAME>@<RAM address>`; file offset = address - base (+ 0x800 for the EXE header).
- `jp`: `\n` = 0x0D, `{0A}` = 0x0A (debug printf), `{10}`-`{13}` = pad-button icons, `{wait}` = 0x15,
  `{5B} {5D} {7B} {7D}` = ASCII `[ ] { }`, half-width katakana as is (KAKU debug screens), printf `%s %d` as is.
- `max`: bytes from the string start through its NUL and the NUL padding to the next 4-byte boundary (room in
  place).
- `refs`: how code reaches it: `ptr@ADDR` (a pointer word), `lui@HI+LO` (the lui and the low-half instruction),
  prefixed `exe:` when the reference is in the EXE. Empty = no direct reference (`notes` says which case): a string
  packed after another in a pool that code indexes from the first one (EVENT/ZMAP heroine initials, one kanji every
  3 bytes), or reached by base + offset (7 GRED strings, KAKU `必殺技3`). Every ref must be rewritten when a string
  moves, and a pool must keep its stride (phase 5/7). The scan matches any word that looks like an address, so a
  ref can be a false positive: confirm in the disassembly before rewriting one.
- Debug-only strings (`兵士0 ID:%d`, `******** アイテム番号...`, `恋愛候補人数 = %d`) are extracted too; phase 5 decides
  which ones the player can see.

## `script/bin/noise.tsv`

`binary, address, run, reason`: reviewed Japanese-looking bytes that are not text (code, image data, the EVE kana
tables at EXE 0x8002D644 / 0x8002E61C, the KAKU glyph list at 0x8009136C, Shift-JIS code tables). Waived addresses
are never extracted; a new unwaived run fails the check.
