"""DVE encoder: every image of NAMEDATA.CHM and the root DVE files decodes (game decoder, unicorn) to the same
pixels and CLUT after re-encoding. STAFF/EVCGDATA/FACEDATA: `python -X utf8 tools/dve.py test FILE`."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import dve  # noqa: E402

TREE = ROOT / "work/disc1/tree"


@pytest.mark.skipif(not (TREE / "NAMEDATA.CHM").exists(), reason="disc 1 not extracted")
def test_corpus_roundtrip():
    files = [TREE / n for n in ("NAMEDATA.CHM", "SYSTEM.DVE", "MS_WIN00.DVE", "STAFF_BG.DVE")]
    assert dve.test(files) == 0


@pytest.mark.skipif(not (TREE / "SYSTEM.DVE").exists(), reason="disc 1 not extracted")
def test_synthetic_8bit_and_4bit():
    import random
    rnd = random.Random(1)
    for mode, ncol in ((0, 16), (4, 256)):
        w, h = 40, 12
        size = w * h * (8 if mode else 4) // 8
        raw = bytes(rnd.choice((0, 0, 0, 0x11, 0x23, rnd.randrange(256))) for _ in range(size))
        clut = [rnd.randrange(0x8000) for _ in range(ncol)]
        enc = dve.encode(w, h, mode, clut, raw)
        assert dve.decode_raw(enc) == (w, h, mode, clut, raw)
