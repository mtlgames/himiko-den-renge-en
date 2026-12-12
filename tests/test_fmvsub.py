"""Movie subtitles (tools/fmvsub.py, gfx/fmv_subs.tsv): rows parse, fit, time sanely; verify() holds each movie."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fmvsub  # noqa: E402
from test_fmv import movie, sector  # noqa: E402


def test_rows_fit_and_do_not_overlap():
    from PIL import ImageFont
    f = ImageFont.truetype(str(fmvsub.FONT), fmvsub.SIZE)
    rows = fmvsub.rows()
    assert rows, "no subtitles"
    for m, rs in rows.items():
        assert m.startswith("HMM_") and len(m) == 6
        for r in rs:
            assert 0 <= r["start"] < r["end"], (m, r["en"])
            assert r["en"] and r["jp"] and r["speaker"], (m, r["start"])
            assert 1 <= len(fmvsub.wrap(r["en"], f)) <= 2
        sp = fmvsub.spans(rs, 10 ** 6)
        for (a, b, _), (c, _, _) in zip(sp, sp[1:]):
            assert a <= b < c, (m, a, b, c)


def test_verify_allows_only_replaced_frames():
    orig = [sector(1), sector(None), sector(2)]
    ok = [sector(1, 7), sector(None), sector(2)]
    ok[0][8:12], ok[0][16:20] = orig[0][8:12], orig[0][16:20]
    assert fmvsub.verify("HMM_01", movie(orig), movie(ok), {0}) == []
    assert fmvsub.verify("HMM_01", movie(orig), movie(ok), {1})


@pytest.mark.parametrize("m", sorted(fmvsub.rows()))
def test_cached_movie_verifies(m):
    for disc in (1, 2, 3):
        p = ROOT / f"work/build/disc{disc}/tree" / fmvsub.rel(m)
        if p.exists():
            break
    else:
        pytest.skip("disc not unpacked")
    orig = p.read_bytes()
    cached = fmvsub.WORK / "cache" / f"{m}_{fmvsub.key(m, orig, fmvsub.rows()[m])}.STR"
    if not cached.is_file():
        pytest.skip("movie not built (python tools/fmvsub.py build)")
    assert fmvsub.verify(m, orig, cached.read_bytes()) == []
