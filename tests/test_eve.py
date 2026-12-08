"""EVE parser: a synthetic script, the text decoder, and (when the discs are extracted) the whole corpus."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eve  # noqa: E402


def test_synthetic_script():
    # 8D b h | 9D h b h | 85 text | 01 expr(var0[imm 5] == imm 1) J | 06 J | 00
    text = bytes([0x55, 0x82, 0xB6, 0x52, 0x61, 0x4C, 0x7D, 0x15, 0x00])  # おじいちゃん{15}
    expr = bytes([0x11, 0x10, 0x05, 0x00, 0x25, 0x29, 0x10, 0x01, 0x00, 0x00])
    data = (bytes([0x8D, 0x13, 0x0A, 0x01, 0x9D, 0x1E, 0x00, 0x0D, 0x2B, 0x00, 0x85]) + text
            + b"\x01" + expr + bytes([0x00, 0x00]) + bytes([0x06, 0x00, 0x00]) + b"\x00")
    ops = eve.parse(data)
    assert [o.code for o in ops] == [0x8D, 0x9D, 0x85, 0x01, 0x06, 0x00]
    assert eve.decode(ops[2].text[1]) == "おじいちゃん{15}"
    assert ops[3].jumps[0][1] == 0 and ops[4].jumps[0][1] == 0
    assert ops[-1].end == len(data)


def test_decode_table_edges():
    assert eve.decode(bytes([0x40, 0x7F, 0xA0, 0xB1, 0xDD, 0xDF])) == "！ぱ　アンず"
    assert eve.decode(bytes([0x13, 0x44, 0x21, 0x0D])) == "{13:44}{21}\n"


def test_stuck_expression_raises():
    with pytest.raises(eve.ParseError):
        eve.parse(bytes([0x95, 0x25, 0x00]))


EVES = sorted((ROOT / "work").glob("disc*/tree/**/*.EVE"))


@pytest.mark.skipif(not EVES, reason="discs not extracted (work/discN/tree)")
def test_every_eve_parses_and_jumps_land_on_ops():
    for f in EVES:
        _, bad = eve.check_file(f)
        assert not bad, f"{f}: {bad[:3]}"
