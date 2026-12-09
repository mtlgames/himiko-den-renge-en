import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import glyphscan  # noqa: E402


def test_decode_mixes_shift_jis_pairs_and_half_width_katakana():
    assert glyphscan.decode("82A882B6") == "おじ"
    assert glyphscan.decode("B182A8") == "ｱお"


def test_typewriter_prefixes_of_the_same_chain_are_dropped():
    log = [
        "JP f10 bt=A:1 82A8",
        "JP f16 bt=A:1 82A882B6",
        "JP f16 bt=B:2 82A8",
        "noise",
    ]
    assert glyphscan.parse(log) == [(16, "A:1", "おじ"), (16, "B:2", "お")]
