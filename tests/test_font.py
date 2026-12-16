"""Descender glyphs (tools/font.py) and the drawer's drop (tools/asm/text.asm glyph_drop / glyph_y)."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import font  # noqa: E402

DAT = ROOT / "work/build/disc1/tree" / font.REL
need_disc = pytest.mark.skipif(not DAT.is_file(), reason="disc 1 not unpacked")


def test_drop_matches_the_asm():
    asm = (ROOT / "tools/asm/text.asm").read_text(encoding="utf-8")
    assert int(re.search(r"^DROP equ (\d+)", asm, re.M).group(1)) == font.DROP
    for ch in font.DESCENDERS:  # the asm compares exactly these codes
        assert f"-0x{ord(ch):X}" in asm, ch


def test_glyph_rows_sit_on_the_baseline():
    base = 10 - font.DROP  # cell row drawn on screen row 10 (the baseline of a, d, u)
    for ch, rows in font.GLYPHS.items():
        assert "#" in rows[base], f"{ch}: nothing on the baseline"
        assert "#" in rows[-1] or "#" in rows[-2], f"{ch}: no tail"
        assert all(r[-1] == "." for r in rows), f"{ch}: column 5 is the spacing column"


@need_disc
def test_patch_changes_only_the_descender_cells():
    orig = DAT.read_bytes()
    new = font.patch(orig)
    assert new != orig and len(new) == len(orig)
    assert font.verify(orig, new) == []
    for ch in font.GLYPHS:
        assert font.read(new, ch) == font.GLYPHS[ch]
    for c in range(0x20, 0x80):
        if chr(c) not in font.GLYPHS:
            assert font.read(new, chr(c)) == font.read(orig, chr(c)), chr(c)
    stray = bytearray(new)
    stray[0x4000] ^= 1
    assert font.verify(orig, bytes(stray))


@pytest.mark.skipif(not (build.ARMIPS.is_file() and DAT.is_file()), reason="no armips or disc 1 not unpacked")
def test_drawer_hooks_in_place():
    exe = build.asm(1, ROOT / "work/build/disc1/tree")[build.EXE_NAME[1]]
    at = lambda a: int.from_bytes(exe[a - 0x8000F800:][:4], "little")  # noqa: E731
    jal = lambda t: 0x0C000000 | (t >> 2) & 0x3FFFFFF  # noqa: E731
    assert at(0x8001CB00) == jal(0x8002E3A8 + 0x60), "lookup call not routed through glyph_drop"
    assert at(0x8001CB04) == 0x27A60010, "delay slot addiu a2,sp,0x10 must stay"
    assert at(0x8001CB70) == 0xA202FFF4, "delay slot sb v0,-0xC(s0) must stay"
    assert at(0x8001CB6C) >> 26 == 3, "the y store is not a jal to glyph_y"
    assert at(0x8001CB90) == 0x2402000B, "sprite height stays 11"
