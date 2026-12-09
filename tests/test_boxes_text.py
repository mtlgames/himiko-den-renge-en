"""Width-gate tooling: the probe-log reader credits a read only to the string whose marker bytes are in RAM."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import boxes_text  # noqa: E402
import insert  # noqa: E402

DISC1 = ROOT / "work/build/disc1/tree"


@pytest.mark.skipif(not (DISC1 / "ZMAP.BIN").is_file(), reason="disc 1 not unpacked")
def test_marker_heads_match_the_marker_build():
    """Every string start holds, in the marker build's file, the bytes marker_heads says (tails included)."""
    out = insert.bin_patches(1, lambda d: DISC1.parent.parent / f"disc{d}/tree", "marker")
    heads = boxes_text.marker_heads()
    checked = 0
    for name, doc in insert.bin_docs():
        rel = insert.EXE_NAME[1] if name == "EXE" else insert.BIN_FILES[name]
        data = out[rel]
        base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
        for e in doc["lines"]:
            if e.get("status") == "unused":
                continue
            a = int(e["id"].split("@")[1], 16)
            want = dict(heads[a])[e["id"]]
            assert len(want) >= 2 and data[a - base + foff:][:len(want)] == want, e["id"]
            checked += 1
    assert checked > 1700


def test_read_logs_credits_only_matching_bytes(tmp_path):
    heads = boxes_text.marker_heads()
    shared = next(a for a, v in heads.items() if len({i.split("@")[0] for i, _ in v}) > 1)
    (eid, want), (other, _) = heads[shared][:2]
    log = tmp_path / "scene" / "log.txt"
    log.parent.mkdir()
    log.write_text(f"TEXT {shared:08X} pc=80010000 ra=80020000 f1 {want.hex().upper()}\n"
                   f"TEXT {shared:08X} pc=80010000 ra=80030000 f2 8EC08DDB0000\n", encoding="utf-8")
    assert boxes_text.read_logs([tmp_path]) == [(eid, "80020000", "scene")]
    assert other != eid


def test_ptr_tables_are_constant_stride_runs():
    """Each table's pointer words sit at one stride (4..16) in one binary, and the map ring labels are one table."""
    where = {}
    for name, doc in insert.bin_docs():
        for e in doc["lines"]:
            where[e["id"]] = (name, sorted(int(r.split("@")[1], 16) for r in e.get("refs", []) if r.startswith("ptr@")))
    tables = boxes_text.ptr_tables()
    assert len(tables) > 50
    for t in tables:
        assert len(t) >= 3 and len({where[i][0] for i in t}) == 1, t
    ring = next(t for t in tables if "ZMAP@80091254" in t)   # 探索 攻撃 偵察 練兵: ring labels, ptr@800BE270..
    assert {"ZMAP@8009125C", "ZMAP@80091264", "ZMAP@8009126C"} <= set(ring)
