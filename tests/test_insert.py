"""Inserter: rebuilt EVE files keep every op and jump, and each bank reference yields the right line."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eve  # noqa: E402
import insert  # noqa: E402

TREE = ROOT / "work/build/disc2/tree"


def test_encode_en():
    assert insert.encode_en("Hi!\nOK{wait}") == b"Hi!\rOK\x15"
    assert insert.encode_en("{12}x") == b"\x12x"


def test_marker_keeps_lines_and_boxes():
    e = {"id": "EVENT1/N0@00011", "jp": "あ\nい{wait}う{wait}"}
    m = insert.marker(e, 20)
    assert m.startswith("[1N0@11]") and m.count("{wait}") == 2 and m.count("\n") == 1


@pytest.mark.skipif(not (TREE / "EVENT1/N0.EVE").is_file(), reason="disc 2 not unpacked")
@pytest.mark.parametrize("name", ["N0", "FIE_C_06"])
def test_rebuild_keeps_ops_and_refs(name):
    data = (TREE / f"EVENT1/{name}.EVE").read_bytes()
    ops = eve.parse(data)
    entries = {f"{o.off:05X}": {"id": f"EVENT1/{name}@{o.off:05X}", "jp": ""} for o in ops if o.text}
    new = insert.rebuild_eve(data, "event", entries)
    texts = [o for o in ops if o.text]
    code_len = len(data) - sum(len(o.text[1]) - 3 for o in texts)
    nops = eve.parse(new[:code_len])
    assert [o.code for o in nops] == [o.code for o in ops]
    starts = {o.off for o in nops} | {code_len}
    for o in nops:
        for _, target in o.jumps:
            assert target in starts
    for old, o in zip(texts, (o for o in nops if o.text)):
        raw = o.text[1]
        assert raw[0] == insert.REF and len(raw) == 3
        at = (raw[1] | raw[2] << 8) * 2
        assert new[at:new.index(b"\0", at)] == insert.expand(old.text[1])
