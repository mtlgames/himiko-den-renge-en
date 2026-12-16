"""Descender glyphs for the game's half-width ASCII font (HMKKNJ.DAT; docs/re/font.md).

The string drawer (EXE 0x8001CA44) draws every glyph as an 11-row sprite from 6x11 cells packed with no gap, and
the original g j p q y squeeze their tails above the baseline (row 10). These five cells are redrawn 2 rows higher
(body rows 2..8, tail rows 9..10), and tools/asm/text.asm (glyph_drop / glyph_y) draws exactly these codes DROP px
lower, so the body sits on the baseline and the tail hangs into the 3 px between rows (rows are 14 px apart).
Every other glyph is untouched.

    python -X utf8 tools/font.py show        # the five cells, original and new, as text
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REL = "HMKKNJ.DAT"
CELL_W, CELL_H = 6, 11
DROP = 2                     # must match DROP in tools/asm/text.asm
ROW_BYTES = 128              # first 32 KiB: a 256 x 256 4-bpp page, uploaded to VRAM (896, 256); ASCII lives here

# Cell rows 0..10 = screen rows DROP..DROP+10 of the text line. x-height of a/d/u: screen rows 4..10, baseline 10.
GLYPHS = {
    "g": ["......", "......", ".##.#.", "#..##.", "#...#.", "#...#.", "#...#.", "#..##.", ".##.#.", "....#.",
          ".###.."],
    "j": ["...#..", "......", "...#..", "...#..", "...#..", "...#..", "...#..", "...#..", "...#..", "...#..",
          ".##..."],
    "p": ["......", "......", "#.##..", "##..#.", "#...#.", "#...#.", "#...#.", "##..#.", "#.##..", "#.....",
          "#....."],
    "q": ["......", "......", ".##.#.", "#..##.", "#...#.", "#...#.", "#...#.", "#..##.", ".##.#.", "....#.",
          "....#."],
    "y": ["......", "......", "#...#.", "#...#.", "#...#.", "#...#.", "#...#.", "#..##.", ".##.#.", "....#.",
          ".###.."],
}
DESCENDERS = "".join(sorted(GLYPHS))


def cell(ch):
    """(u, bit plane) of an ASCII glyph, as the glyph lookup EXE 0x8001C5C4 computes them."""
    i = ord(ch) - 0x20
    return (i >> 2) * CELL_W, i & 3


def _offset(x, y):
    return y * ROW_BYTES + x // 2, 4 if x & 1 else 0      # low nibble = left pixel


def read(data, ch):
    u, k = cell(ch)
    rows = []
    for y in range(CELL_H):
        row = ""
        for x in range(CELL_W):
            off, sh = _offset(u + x, y)
            row += "#" if data[off] >> (sh + k) & 1 else "."
        rows.append(row)
    return rows


def patch(data):
    """HMKKNJ.DAT with the descender cells redrawn; only their own bit plane changes."""
    out = bytearray(data)
    for ch, rows in GLYPHS.items():
        assert len(rows) == CELL_H and all(len(r) == CELL_W for r in rows), ch
        u, k = cell(ch)
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                off, sh = _offset(u + x, y)
                bit = 1 << (sh + k)
                out[off] = (out[off] | bit) if c == "#" else (out[off] & ~bit)
    return bytes(out)


def verify(orig, new):
    """Every changed bit is a descender cell's own plane; returns problems (build.verify_bins)."""
    bad = []
    allowed = {}
    for ch in GLYPHS:
        u, k = cell(ch)
        for y in range(CELL_H):
            for x in range(CELL_W):
                off, sh = _offset(u + x, y)
                allowed[off] = allowed.get(off, 0) | 1 << (sh + k)
    if len(orig) != len(new):
        bad.append(f"{REL}: size {len(new)} != {len(orig)}")
    for off, (a, b) in enumerate(zip(orig, new)):
        if (a ^ b) & ~allowed.get(off, 0):
            bad.append(f"{REL}: byte {off:#x} changed outside the descender cells")
            if len(bad) > 8:
                break
    if read(new, "a") != read(orig, "a"):
        bad.append(f"{REL}: 'a' changed")
    return bad


def main():
    if sys.argv[1:] != ["show"]:
        sys.exit(__doc__)
    sys.path.insert(0, str(ROOT))
    import build
    data = (build.unpack(1) / "tree" / REL).read_bytes()
    new = patch(data)
    for ch in DESCENDERS:
        for a, b in zip(read(data, ch), read(new, ch)):
            print(f"{ch}  {a}   {b}")
        print()


if __name__ == "__main__":
    main()
