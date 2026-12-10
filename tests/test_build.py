"""Identity build (slow: unpacks and rebuilds all three discs) and the patch staging rules (fast, no disc tools)."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import insert  # noqa: E402

HAVE_ROM = all((ROOT / "rom" / (build.NAME.format(d) + ".cue")).is_file() for d in (1, 2, 3))


@pytest.mark.slow
@pytest.mark.skipif(not HAVE_ROM, reason="no dump in rom/")
@pytest.mark.parametrize("disc", [1, 2, 3])
def test_identity_build(disc, monkeypatch):
    monkeypatch.setattr(build, "patches", lambda d: {})
    want = build.original_sha1()
    for orig, sha in build.build(disc):
        assert sha == want[orig.name], f"{orig.name} not byte-identical"


def fake_dump(tmp_path):
    (tmp_path / "tree/EV").mkdir(parents=True)
    (tmp_path / "tree/EV/A.EVE").write_bytes(b"x" * 3000)
    (tmp_path / "tree/lic.dat").write_bytes(b"L")
    (tmp_path / "layout.xml").write_text(
        '<iso_project><track type="data"><license file="tree/lic.dat"/><directory_tree>'
        '<dir name="EV" source="tree/EV"><file name="A.EVE" source="tree/EV/A.EVE" type="data" offs="30"/>'
        '<dummy sectors="150" type="0" offs="40"/></dir>'
        '</directory_tree></track></iso_project>', encoding="utf-8")
    return tmp_path


def test_stage_points_edits_at_stage_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "ROOT", tmp_path / "repo")
    src = fake_dump(tmp_path / "dump")
    layout = build.stage(9, src, {"EV/A.EVE": b"y" * 4096})
    f = next(ET.parse(layout).iter("file"))
    assert Path(f.get("source")).read_bytes() == b"y" * 4096
    assert f.get("offs") == "30"


def test_stage_refuses_growth_past_sectors(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "ROOT", tmp_path / "repo")
    src = fake_dump(tmp_path / "dump")
    with pytest.raises(SystemExit, match="LBA move"):
        build.stage(9, src, {"EV/A.EVE": b"y" * 4097}, relocate=False)


def test_stage_moves_grown_file_to_track_end(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "ROOT", tmp_path / "repo")
    src = fake_dump(tmp_path / "dump")
    layout = build.stage(9, src, {"EV/A.EVE": b"y" * 4097})
    tree = ET.parse(layout)
    assert next(tree.iter("file")).get("offs") == "40"
    hole, end = list(tree.iter("dummy"))
    assert (hole.get("offs"), hole.get("sectors")) == ("30", "2")   # old sectors stay valid (empty Form 1)
    assert end.get("offs") == "43"


def test_stage_refuses_unknown_file(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "ROOT", tmp_path / "repo")
    src = fake_dump(tmp_path / "dump")
    with pytest.raises(SystemExit, match="not on the disc"):
        build.stage(9, src, {"EV/B.EVE": b"y"})


# Where tools/asm/*.asm may write, per file: (RAM start, length). RAM = file offset + base. A wrong .open header size
# once put both text readers 0x800 bytes late: the build booted, overwrote other code and kept the old readers.
ASM_BASE = {"EXE": 0x8000F800, "EVENT.BIN": 0x800911B0, "ZMAP.BIN": 0x800911B0}
ASM_RANGES = {"EXE": [(0x8002D3D0, 0xBC), (0x8002E3A8, 0xBC)], "EVENT.BIN": [(0x80093640, 4)],
              # 軍団情報 row drawer: base x, class/count columns, the jump to the wide-panel stub
              "ZMAP.BIN": [(0x800AEAB8, 4), (0x800B07FC, 4), (0x800B08A4, 4), (0x800B08FC, 4), (0x800B0964, 4), (0x800B09C8, 4),
                           (0x800B0A10, 4), (0x800B0A34, 4), (0x800B0A70, 4), (0x800B0C28, 4),
                           # 隊長情報 level x and panel calls; 兵士情報 class/HP x and row panel calls
                           (0x800B0014, 4), (0x800B0514, 4), (0x800B055C, 4), (0x800AEED4, 4), (0x800AEF34, 4),
                           (0x800AF3A0, 4), (0x800AF3EC, 4), (0x800AF44C, 4),
                           (insert.GROW_LIMIT["ZMAP"], 0x100)]}   # cap_panel/sol_panel past ZMAP's end
ZMAP_CODE_END = insert.GROW_LIMIT["ZMAP"] + 0x100  # the stubs' .area end: armips pads the file to it


def changed_runs(a, b):
    runs, i = [], 0
    while i < len(a):
        if a[i] != b[i]:
            j = i
            while j < len(a) and a[j] != b[j]:
                j += 1
            runs.append((i, j))
            i = j
        i += 1
    return runs


@pytest.mark.skipif(not (build.ARMIPS.is_file() and (ROOT / "work/build/disc1/tree/EVENT.BIN").is_file()),
                    reason="no armips or disc 1 not unpacked")
def test_asm_writes_only_its_ranges():
    tree = ROOT / "work/build/disc1/tree"
    out = build.asm(1, tree)
    for rel, new in out.items():
        key = "EXE" if rel == build.EXE_NAME[1] else rel
        orig = (tree / rel).read_bytes()
        base, ranges = ASM_BASE[key], ASM_RANGES[key]
        if key == "ZMAP.BIN":  # grows to the stubs' end (zeros between its end and them)
            assert len(new) == max(len(orig), ZMAP_CODE_END - base), rel
            orig = orig.ljust(len(new), b"\0")
        assert len(new) == len(orig), rel
        runs = changed_runs(orig, new)
        assert runs, f"{rel}: asm changed nothing"
        for s, e in runs:
            assert any(r <= s + base and e + base <= r + n for r, n in ranges), \
                f"{rel}: write at {s + base:08X}..{e + base:08X} outside {[hex(r) for r, _ in ranges]}"
    exe = out[build.EXE_NAME[1]]
    word = int.from_bytes(exe[0x8002D3D0 + 0x18 - 0x8000F800:][:4], "little")
    assert word == 0x916E0001, f"reader 1 not in place: {word:08X} (want lbu t6,1(t3))"
    # the script buffer's size is the delay slot of the first malloc call (jal 0x8002EEC4 at 0x8009363C); the
    # `lui a0, 1` right after it sizes the next buffer (patching that one froze every N0 scene)
    ev = out["EVENT.BIN"]
    at = lambda a: int.from_bytes(ev[a - 0x800911B0:][:4], "little")  # noqa: E731
    assert at(0x8009363C) == 0x0C000000 | (0x8002EEC4 >> 2) & 0x3FFFFFF, "first malloc call moved"
    assert at(0x80093640) == 0x3C040002, f"script buffer not 0x20000: {at(0x80093640):08X} (want lui a0,2)"
    assert at(0x80093644) == 0x3C040001, "the second buffer must keep 0x10000"
