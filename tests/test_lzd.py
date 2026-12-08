"""LZD codec: synthetic round trip, and (when disc 1 is extracted) every TACTDATA file."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lzd  # noqa: E402

TACT = ROOT / "work/disc1/tree/TACTDATA"


def test_synthetic_roundtrip():
    data = bytes(range(40)) * 50 + b"\x00" * 300 + b"abcabcabcabd" * 20
    packed = lzd.compress(data)
    assert len(packed) < len(data)
    assert lzd.decompress(packed) == (data, len(packed))


@pytest.mark.skipif(not TACT.exists(), reason="disc 1 not extracted")
def test_corpus_decompresses_exactly_and_roundtrips():
    files = sorted(TACT.glob("*.LZD"))
    assert len(files) == 317
    tims = 0
    for f in files:
        d = f.read_bytes()
        raw, used = lzd.decompress(d)
        assert used == len(d), f.name
        tims += raw[:4] == b"\x10\x00\x00\x00"
    assert tims == 198  # the rest: SCENE*.LZD maps (117, one empty), TCCMN.LZD (a pack)
    for f in files[:20]:
        raw, _ = lzd.decompress(f.read_bytes())
        assert lzd.decompress(lzd.compress(raw))[0] == raw, f.name
