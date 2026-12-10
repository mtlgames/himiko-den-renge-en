"""Opening movie credits (tools/fmv.py): verify() holds a re-encoded STR to its replaced frames' video sectors."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fmv  # noqa: E402


def sector(frame=None, fill=0):
    """A 2336-byte sector: an MDEC video chunk of STR frame `frame`, or an audio-like sector (frame None)."""
    s = bytearray([fill]) * fmv.SECT
    if frame is not None:
        s[8:12] = b"\x60\x01\x01\x80"
        s[16:20] = frame.to_bytes(4, "little")
    return s


def movie(sectors):
    return b"".join(bytes(s) for s in sectors)


def test_verify_allows_only_replaced_frames():
    orig = [sector(1), sector(1), sector(None), sector(2), sector(None)]
    assert fmv.verify(movie(orig), movie(orig), {0}) == []
    ok = [sector(1, 7), sector(1, 7), sector(None), sector(2), sector(None)]
    for i in (0, 1):  # keep the STR header of the changed chunks
        ok[i][8:12], ok[i][16:20] = orig[i][8:12], orig[i][16:20]
    assert fmv.verify(movie(orig), movie(ok), {0}) == []
    assert fmv.verify(movie(orig), movie(ok), {1})  # frame 0 changed but only frame 1 replaced
    audio = list(orig)
    audio[2] = sector(None, 9)
    assert fmv.verify(movie(orig), movie(audio), {0, 1})  # a non-video sector changed
    assert fmv.verify(movie(orig), movie(orig)[:-fmv.SECT], {0})  # size changed


def test_cards_parse():
    rows = fmv.cards()
    assert [r["card"] for r in rows] == ["V1", "V2", "V3", "V4", "H1", "H2", "H3", "H4"]
    for r in rows:
        assert r["first"] <= r["last"] < fmv.NFRAMES and r["move"] in "sd" and r["en"]
        x, y, w, h = r["area"]
        assert 0 <= x and x + w <= fmv.W and 0 <= y and y + h <= fmv.H
        lw, lh = fmv.lettering(r).size
        assert lw <= w and lh <= h, (r["card"], lw, lh, r["area"])


@pytest.mark.skipif(not (ROOT / "work/build/disc1/tree" / fmv.REL).exists(), reason="disc 1 not unpacked")
def test_cached_movie_verifies():
    orig = (ROOT / "work/build/disc1/tree" / fmv.REL).read_bytes()
    cached = fmv.WORK / "cache" / f"{fmv.key(orig)}.STR"
    if not cached.is_file():
        pytest.skip("movie not built (python tools/fmv.py build)")
    assert fmv.verify(orig, cached.read_bytes()) == []
