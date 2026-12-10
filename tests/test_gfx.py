"""Graphics redraws: every group renders, its archive rebuilds and passes gfx.verify (the build's check)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

TREE = ROOT / "work/disc1/tree"


def test_chm_build_keeps_untouched_entries():
    import struct
    blocks = [b"abcd", b"efghij", b"k"]
    data = bytearray(8 * len(blocks))
    for i, b in enumerate(blocks):
        struct.pack_into("<2I", data, 8 * i, len(data), len(b))
        data += b
    new = gfx.chm_build(bytes(data), {1: b"XY"})
    ents = gfx.chm_entries(new)
    got = [new[o:o + s] for o, s in ents]
    assert got[0] == b"abcd" and got[1].rstrip(b"\0") == b"XY" and got[2].rstrip(b"\0") == b"k"


@pytest.mark.skipif(not (TREE / "NAMEDATA.CHM").exists(), reason="disc 1 not extracted")
def test_groups_rebuild_and_verify():
    out = gfx.patches(1, TREE)
    assert "NAMEDATA.CHM" in out
    for rel, new in out.items():
        orig = (TREE / rel).read_bytes()
        if rel.endswith(".CHM"):
            assert gfx.verify(rel, orig, new) == []
        elif rel == gfx.TCCMN:                  # the 対 image only, same decompressed length, sectors kept
            import lzd
            a, b = lzd.decompress(orig)[0], lzd.decompress(new)[0]
            diff = [i for i in range(len(a)) if a[i] != b[i]]
            assert len(a) == len(b) and diff
            assert all(any(lo <= i < hi for lo, hi in gfx.versus_spans()) for i in diff)
            assert -(-len(new) // 2048) <= -(-len(orig) // 2048)
        elif rel == gfx.STAFF_BG:               # staff-roll glows widened
            assert gfx.verify_glow(rel, orig, new) == []
        elif rel.endswith(".LZD"):              # TACTDATA seals and result banners: pixels only
            assert gfx.verify_tim_lzd(rel, orig, new) == []
            assert new != orig
        elif rel in gfx.vlz_files():          # VLZ images (tests/test_vlz.py)
            assert gfx.verify_vlz(rel, orig, new) == []
        elif rel in gfx.VLZ_EMBED:            # EVENT.BIN: only its VLZ block changes, and it still decodes
            spans = gfx.vlz_spans(rel, orig)
            diff = [i for i in range(len(orig)) if orig[i] != new[i]]
            assert diff and all(any(a <= i < b for a, b in spans) for i in diff)
            for a, b in spans:
                assert gfx.verify_vlz(rel, orig[a:b], new[a:b]) == []
        else:                                 # the EXE: only the loading images' pixels change
            spans = gfx.loading_spans(orig)
            diff = [i for i in range(len(orig)) if orig[i] != new[i]]
            assert diff and all(any(a <= i < b for a, b in spans) for i in diff)


@pytest.mark.skipif(not (TREE / "TACTDATA/NMP000.LZD").exists(), reason="disc 1 not extracted")
def test_verify_tim_lzd_catches_a_changed_clut():
    import lzd
    orig = (TREE / "TACTDATA/NMP000.LZD").read_bytes()
    tim = bytearray(lzd.decompress(orig)[0])
    tim[20] ^= 0xFF                             # a CLUT word
    assert gfx.verify_tim_lzd("TACTDATA/NMP000.LZD", orig, lzd.compress(bytes(tim)))


@pytest.mark.skipif(not (TREE / "NAMEDATA.CHM").exists(), reason="disc 1 not extracted")
def test_verify_catches_a_broken_block():
    orig = (TREE / "NAMEDATA.CHM").read_bytes()
    o, s = gfx.chm_entries(orig)[0]
    bad = bytearray(orig[o:o + s])
    bad[4] ^= 2                                    # width 96 -> 98
    new = gfx.chm_build(orig, {0: bytes(bad)})
    assert gfx.verify("NAMEDATA.CHM", orig, new)


@pytest.mark.skipif(not (TREE / "EVCGDATA.CHM").exists(), reason="disc 1 not extracted")
def test_chm_build_keeps_evcgdata_layout():
    """EVCGDATA is not in index order and shares blocks: a rebuild changes only the replaced slots."""
    orig = (TREE / "EVCGDATA.CHM").read_bytes()
    assert gfx.chm_build(orig, {}) == orig
    new = gfx.chm_build(orig, gfx.cards_blocks(orig))
    a, b = gfx.chm_entries(orig), gfx.chm_entries(new)
    rows = gfx.cards_rows()
    for i in range(len(a)):
        if i not in rows:
            assert a[i] == b[i]                               # untouched: same slot, same bytes
            assert new[b[i][0]:b[i][0] + b[i][1]] == orig[a[i][0]:a[i][0] + a[i][1]]
        else:                                                 # in its own slot, or appended past the end
            assert b[i][0] == a[i][0] and b[i][1] <= a[i][1] or b[i][0] >= len(orig)


@pytest.mark.parametrize("disc", [1, 3])
def test_staff_build(disc, monkeypatch):
    """STAFF.CHM (offset table, no sizes): an empty TSV rebuilds it byte for byte; the full one passes verify_staff
    (no growth: maybe loaded whole); a block grown past the original is caught."""
    tree = ROOT / f"work/disc{disc}/tree"
    if not (tree / "STAFF.CHM").exists():
        pytest.skip("disc not extracted")
    orig = (tree / "STAFF.CHM").read_bytes()
    new = gfx.staff_build(orig)
    assert gfx.verify("STAFF.CHM", orig, new) == []
    assert len(gfx.staff_rows()) == 414
    monkeypatch.setattr(gfx, "staff_rows", lambda: {})
    assert gfx.staff_build(orig) == orig
    tab = gfx.staff_table(orig)
    big = orig + bytes(8)
    assert gfx.verify("STAFF.CHM", orig, big)                    # grew
    assert len(tab) == 443


def test_every_name_fits_the_bar():
    for idx, _jp, en in gfx.names_rows():
        t = gfx.plate_lettering(en)
        assert t.im.width <= gfx.PLATE_W - 2 * gfx.BAND_X, en
