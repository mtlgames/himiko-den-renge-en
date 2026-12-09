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
        if name in insert.LZD_BINS:
            data = insert.lzd.decompress(data)[0]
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
    assert boxes_text.read_logs([tmp_path]) == [(eid, "?:80020000", "scene", ())]
    assert other != eid


def test_code_owner_tells_overlays_apart():
    """The overlays load at the same addresses: the call word before a return address picks the binary."""
    words = boxes_text.code_words()
    if "ZMAP" not in words:
        pytest.skip("work/build/disc1 not dumped")
    base, foff, data = words["ZMAP"]
    o = 0x8009CDD4 - base + foff   # ZMAP's draw wrapper: jal 0x8001CA44
    call = f"{int.from_bytes(data[o:o + 4], 'little'):08X}"
    assert boxes_text.code_owner("8009CDDC", call, words) == "ZMAP:8009CDDC"
    assert boxes_text.code_owner("8009CDDC", None, words) == "?:8009CDDC"
    assert boxes_text.code_owner("8009CDDC", "FFFFFFFF", words) == "?:8009CDDC"


def _code(base, ws):
    return {"EXE": (base, 0, b"".join(w.to_bytes(4, "little") for w in ws))}


def test_tty_only_needs_the_string_in_a0_up_to_a_printf_jal():
    """A string counts as TTY-only when its address goes to a0 and the next jal is the BIOS printf stub; another
    argument register, a0 overwritten before the call, or a jal elsewhere keep it in the gate."""
    stub = [0x240A00A0, 0x01400008, 0x2409003F]
    jal_stub = 0x0C000000 | ((0x80000000 + 0x40) >> 2) & 0x3FFFFFF   # stub at base + 0x40
    lui, addiu_a0, addiu_a1, nop = 0x3C028009, 0x24441234, 0x24451234, 0
    words = _code(0x80000000, [lui, addiu_a0, nop, jal_stub, nop] + [nop] * 11 + stub)
    stubs = boxes_text.printf_stubs(words)
    assert stubs == {0x80000040}
    e = {"refs": ["lui@80000000+80000004"]}
    assert boxes_text.tty_only(e, "EXE", words, stubs)
    for ws in ([lui, addiu_a1, nop, jal_stub, nop],                 # string in a1 (a sprintf format, a draw arg)
               [lui, addiu_a0, 0x24040000, jal_stub, nop],          # a0 overwritten before the call
               [lui, addiu_a0, nop, jal_stub, 0x24040000],          # ... or in the delay slot
               [lui, addiu_a0, nop, 0x0C000000, nop]):              # jal elsewhere
        words = _code(0x80000000, ws + [nop] * 11 + stub)
        assert not boxes_text.tty_only(e, "EXE", words, stubs), ws
    assert not boxes_text.tty_only({"refs": ["ptr@80000010"]}, "EXE", words, stubs)
    # a0 loaded in the jal's own delay slot (EXE 8002AC2C: lui; jal printf; addiu a0)
    words = _code(0x80000000, [lui, jal_stub, addiu_a0] + [nop] * 13 + stub)
    assert boxes_text.tty_only({"refs": ["lui@80000000+80000008"]}, "EXE", words, stubs)
    words = _code(0x80000000, [lui, 0x0C000000, addiu_a0] + [nop] * 13 + stub)
    assert not boxes_text.tty_only({"refs": ["lui@80000000+80000008"]}, "EXE", words, stubs)


def test_caller_key_climbs_past_wrappers():
    names = {"8009CDDC": "up", "800306D0": "up"}
    assert boxes_text.caller_key("800A0000", ("80091234",), names) == "800A0000"
    assert boxes_text.caller_key("8009CDDC", ("8009CDDC", "800306D0", "80091234"), names) == "8009CDDC>80091234"
    assert boxes_text.caller_key("8009CDDC", (), names) == "8009CDDC>?"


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


def test_unseen_table_members_take_the_nearest_seed():
    """One pointer run, two arrays back to back (grades F..S, then weapons): each side keeps its own seed's box."""
    F, E, C, B, S, sword, blade, spear = (f"Z@{0x80001000 + 8 * k:08X}" for k in range(8))   # one string pool
    table = [F, E, C, B, S, sword, blade, spear]
    got = boxes_text.nearest_seeds(table, {B: {}, blade: {}})
    assert got[F] == [B] and got[S] == [B] and got[sword] == [blade] and got[spear] == [blade]
    assert boxes_text.nearest_seeds([F, E, C, B], {F: {}, B: {}})[E] == [F]
    assert boxes_text.nearest_seeds([F, E, C], {F: {}, C: {}})[E] == [F, C]
    assert boxes_text.nearest_seeds([F, E], {}) == {}


def test_interleaved_records_keep_their_field():
    """EVENT's equipment table alternates name, description: each unseen member takes the seed of its own field."""
    t = [f"E@{0x80002000 + 0x10 * k:08X}" for k in range(8)]
    got = boxes_text.nearest_seeds(t, {t[0]: {"name": 1}, t[1]: {"desc": 1}})
    assert [got[t[k]] for k in range(2, 8)] == [[t[0]], [t[1]]] * 3
    same = boxes_text.nearest_seeds(t, {t[0]: {"name": 1}, t[1]: {"name": 1}})
    assert same[t[4]] == [t[1]]   # seeds agree: plain nearest
    tail = t + [f"E@{0x80003000 + 0x10 * k:08X}" for k in range(3)]   # a pool jump, no seed of its own
    got = boxes_text.nearest_seeds(tail, {t[0]: {"name": 1}, t[1]: {"desc": 1}})
    assert [got[tail[k]] for k in (8, 9, 10)] == [[t[0]], [t[1]], [t[0]]]   # still in phase


def test_a_jump_in_the_string_pool_starts_a_new_array():
    """Grades F..S point to ZMAP 80092F8C..80092F74, weapons to 800930F4..: a weapon next to the grades still takes
    the weapon seed, however far away it sits in the run."""
    grades = [f"ZMAP@{0x80092F8C - 4 * k:08X}" for k in range(7)]
    weapons = [f"ZMAP@{0x800930F4 - 0xC * k:08X}" for k in range(10)]
    table = grades + weapons
    assert [len(s) for s in boxes_text.segments(table)] == [7, 10]
    got = boxes_text.nearest_seeds(table, {grades[3]: {}, weapons[9]: {}})
    assert got[weapons[0]] == [weapons[9]] and got[grades[6]] == [grades[3]]
    lone = boxes_text.nearest_seeds(table + ["ZMAP@80099000"], {grades[3]: {}, weapons[9]: {}})
    assert lone["ZMAP@80099000"] == [weapons[9]]   # a segment with no seed: nearest in the whole run


def test_groups_give_a_table_member_one_row_per_group(tmp_path, monkeypatch):
    """Two probed seeds of one table, two callers each, the unseen member between them: it gets one row per group,
    not per seed, and its TEXT rows hold each group once."""
    ring = next(t for t in boxes_text.ptr_tables() if "ZMAP@80091254" in t)
    a, b = ring[0], ring[2]
    ring = [a, b, ring[1]]
    reads = [(a, "80020000", "s", ()), (a, "80030000", "s", ()), (b, "80020000", "s", ()), (b, "80040000", "s", ())]
    monkeypatch.setattr(boxes_text, "GROUPS", tmp_path / "groups.tsv")
    monkeypatch.setattr(boxes_text, "read_logs", lambda dirs: reads)
    boxes_text.cmd_groups(type("A", (), {"logdir": [], "fresh": True})())
    rows = [ln.split("\t") for ln in (tmp_path / "groups.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    other = [r for r in rows if r[0] == ring[2]]
    assert sorted(r[1] for r in other) == ["ra:80020000", "ra:80030000", "ra:80040000"]
    assert boxes_text.load_groups()[ring[2]] == ["ra:80020000", "ra:80030000", "ra:80040000"]


def test_a_hand_row_replaces_the_probe_rows_of_its_string(tmp_path, monkeypatch):
    """A probed string with a hand row keeps only the hand group (one caller can draw several boxes)."""
    ring = next(t for t in boxes_text.ptr_tables() if "ZMAP@80091254" in t)
    a = ring[0]
    (tmp_path / "groups.tsv").write_text(f"# head\n{a}\tmy_box\thand\twhy\n", encoding="utf-8")
    monkeypatch.setattr(boxes_text, "GROUPS", tmp_path / "groups.tsv")
    monkeypatch.setattr(boxes_text, "read_logs", lambda dirs: [(a, "80020000", "s", ())])
    boxes_text.cmd_groups(type("A", (), {"logdir": [], "fresh": True})())
    assert boxes_text.load_groups()[a] == ["my_box"]


def test_op_c0_options_are_plates_and_op_87_options_a_box(monkeypatch):
    """Op C0 (three fixed-width plates, ids `.0 .1 .2`) and op 87 (one centred box, all options in one entry) are
    different boxes: `choice_plate` and `choice`."""
    monkeypatch.setattr(boxes_text, "bin_entries", lambda: [])
    rows = {r[0]: r[1] for r in boxes_text.text_rows()}
    assert rows["EVENT1/CHR_10@003D9.2"] == "choice_plate"
    assert rows["EVENT1/CHR_04@03081#opt0"] == "choice"
    assert rows["EVENT1/CHR_04@03081#opt5"] == "choice"
