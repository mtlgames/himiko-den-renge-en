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


ASM_BASE, ASM_RANGES = build.ASM_BASE, build.ASM_RANGES   # where tools/asm/*.asm may write (build.py)
assert ASM_RANGES["ZMAP.BIN"][-1][0] == insert.GROW_LIMIT["ZMAP"], "ZMAP stub range moved: update build.ASM_RANGES"
ZMAP_CODE_END = insert.GROW_LIMIT["ZMAP"] + 0x100  # the stubs' .area end: armips pads the file to it


@pytest.mark.skipif(not (build.ARMIPS.is_file() and (ROOT / "work/build/disc1/tree/EVENT.BIN").is_file()),
                    reason="no armips or disc 1 not unpacked")
def test_verify_bins_catches_a_stray_write():
    tree = ROOT / "work/build/disc1/tree"
    out = build.asm(1, tree)
    build.verify_bins(1, tree, out)               # the asm alone writes only allowed bytes
    ev = bytearray(out["EVENT.BIN"])
    ev[0x8009EC00 - 0x800911B0] ^= 0xFF           # code next to the talisman patch, no string or ref there
    out["EVENT.BIN"] = bytes(ev)
    with pytest.raises(SystemExit, match="romdiff"):
        build.verify_bins(1, tree, out)


def test_write_log_takes_only_free_room():
    log = insert.WriteLog(b"\0" * 32)
    log.freed(0, 8)
    log.freed(8, 12)                             # adjacent free spans join
    log.take(4, 10, "a")
    assert sorted(log.free) == [(0, 4), (10, 12)]
    with pytest.raises(ValueError, match="not free"):
        log.take(11, 14, "b")
    log.wrote(4, b"abc\0", "a")
    assert (4, b"\0" * 4, b"abc\0", "a") in log.entries(32)


@pytest.mark.skipif(not (ROOT / "work/build/disc1/tree/EVENT.BIN").is_file(), reason="disc 1 not unpacked")
def test_verify_bins_checks_the_write_log():
    """With the log, a string's freed room is no longer allowed wholesale: a stray byte there fails."""
    tree = ROOT / "work/build/disc1/tree"
    logs = {}
    out = insert.bin_patches(1, lambda d: ROOT / f"work/build/disc{d}/tree", "normal", logs=logs)
    build.verify_bins(1, tree, out, logs)
    lo, hi = max(logs["EVENT.BIN"].free, key=lambda s: s[1] - s[0])
    ev = bytearray(out["EVENT.BIN"])
    ev[lo] ^= 0x41                                # inside a room a string gave up
    out["EVENT.BIN"] = bytes(ev)
    with pytest.raises(SystemExit, match="romdiff"):
        build.verify_bins(1, tree, out, logs)


@pytest.mark.skipif(not (ROOT / "work/build/disc1/tree/EVENT0/E_00.EVE").is_file(), reason="disc 1 not unpacked")
def test_eve_structure_catches_a_changed_op():
    tree = ROOT / "work/build/disc1/tree"
    new = insert.eve_patches(1, lambda d: ROOT / f"work/build/disc{d}/tree")["EVENT0/E_00.EVE"]
    assert build.eve_structure(tree / "EVENT0/E_00.EVE", new) == []
    import eve
    first_jump = next(o for o in eve.parse(new[:200]) if o.jumps)
    at = first_jump.jumps[0][0]
    bad = bytearray(new)
    bad[at] ^= 0x02                               # a jump lands elsewhere
    assert build.eve_structure(tree / "EVENT0/E_00.EVE", bytes(bad))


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
    # talisman count: the asm pokes an ASCII digit at byte TALISMAN_DIGIT of the copied line; the English must
    # have its '0' there and fit the 42-byte copy
    import json
    line = next(e for e in json.loads((ROOT / "script/bin/EVENT.json").read_text(encoding="utf-8"))["lines"]
                if e["id"] == "EVENT@80091D10")
    en = insert.codec.sjis_encode(line["en"])
    assert len(en) + 1 <= 42 and en[38:39] == b"0", en
    assert at(0x8009EC20) == 0xA0820026, f"talisman digit store: {at(0x8009EC20):08X} (want sb v0,38(a0))"
