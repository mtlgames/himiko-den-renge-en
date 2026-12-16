"""Inserter: rebuilt EVE files keep every op and jump, and each bank reference yields the right line."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eve  # noqa: E402
import insert  # noqa: E402

TREE = ROOT / "work/build/disc2/tree"


def test_paged_clears_after_mid_wait():
    assert insert.paged(insert.encode_en("A.{wait}B{wait}")) == b"A.\x15\x0cB\x15"
    assert insert.paged(b"A\x15\x0cB\x15") == b"A\x15\x0cB\x15"


def test_zmap_plates_fit_english_names():
    assert insert.cells(b"Kutani\0") == 6 and insert.cells("九峪".encode("cp932") + b"\0x") == 4
    if not (TREE / "ZMAP.BIN").exists():
        pytest.skip("disc 2 not unpacked")
    orig = (TREE / "ZMAP.BIN").read_bytes()
    assert insert.zmap_plates(orig, orig) == orig  # the original's sizes already fit its kanji
    new = bytearray(orig)
    rec = insert.PLATE_TABLE - 0x800911B0
    ptr = struct.unpack_from("<I", new, rec)[0] - 0x800911B0
    new[ptr:ptr + 7] = b"Kutani\0"
    out = insert.zmap_plates(orig, bytes(new))
    assert out[rec + 8] == 3 and out[rec + 9] == 3  # name 2 -> 3 (36 px), reading stays 3
    assert sum(a != b for a, b in zip(out, new)) == 1


def test_encode_en():
    assert insert.encode_en("Hi!\nOK{wait}") == b"Hi!\rOK\x15"
    assert insert.encode_en("{12}x") == b"\x12x"


def test_marker_keeps_lines_and_boxes():
    e = {"id": "EVENT1/N0@00011", "jp": "あ\nい{wait}う{wait}"}
    m = insert.marker(e, 20)
    assert m.startswith("[1N0@11]") and m.count("{wait}") == 2 and m.count("\n") == 1


def inline_entries(name, ops, jp="a\nb"):
    out = {}
    for o in ops:
        kind = insert.INLINE_OPS.get(o.code)
        if kind and o.strs:
            keys = [f"{o.off:05X}.{k}" for k in range(len(o.strs))] if o.code == 0xC0 else [f"{o.off:05X}"]
            for k in keys:
                out[k] = {"id": f"EVENT1/{name}@{k}", "jp": jp, "kind": kind}
    return out


E00 = TREE.parents[1] / "disc1/tree/EVENT0/E_00.EVE"


@pytest.mark.skipif(not E00.is_file(), reason="disc 1 not unpacked")
def test_marker_rewrites_choices_inline():
    data = E00.read_bytes()
    ops = eve.parse(data)
    entries = {f"{o.off:05X}": {"id": f"EVENT0/E_00@{o.off:05X}", "jp": "x", "kind": "line"} for o in ops if o.text}
    entries.update(inline_entries("E_00", ops, jp="光の中に入る\n鈴を捨てる"))
    info = {}
    new = insert.rebuild_eve(data, "event", entries, "marker", info=info)
    nops = eve.parse(new[:info["code_len"]])
    assert [o.code for o in nops] == [o.code for o in ops]
    choices = [o.strs[0][1] for o in nops if o.code == 0x87]
    assert choices and all(c.startswith(b"[1E_00@") and c.count(b"\r") == 1 for c in choices)
    assert all(b < 0x80 for c in choices for b in c)


@pytest.mark.skipif(not (TREE / "EVENT1/N0.EVE").is_file(), reason="disc 2 not unpacked")
@pytest.mark.parametrize("name", ["N0", "FIE_C_06"])
def test_rebuild_keeps_ops_and_refs(name):
    data = (TREE / f"EVENT1/{name}.EVE").read_bytes()
    ops = eve.parse(data)
    entries = {f"{o.off:05X}": {"id": f"EVENT1/{name}@{o.off:05X}", "jp": "", "kind": "line"} for o in ops if o.text}
    entries.update(inline_entries(name, ops))
    info = {}
    new = insert.rebuild_eve(data, "event", entries, info=info)
    texts = [o for o in ops if o.text]
    code_len = len(data) - sum(len(o.text[1]) - 3 for o in texts)
    assert info["code_len"] == code_len
    nops = eve.parse(new[:code_len])
    assert [[s for _, s in o.strs] for o in nops] == [[s for _, s in o.strs] for o in ops]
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


def test_bin_marker_keeps_bytes_and_tokens():
    e = {"id": "ZMAP@80092AB8", "jp": "九峪様\n次は%s城を攻めましょう {12}はい"}
    m = insert.bin_marker(e, "Z7")
    assert m.startswith("Z7.") and "%s" in m and "{12}" in m and m.count("\n") == 1
    assert len(insert.codec.sjis_encode(m)) == len(insert.codec.sjis_encode(e["jp"]))
    assert all(ord(c) < 0x80 for c in m)


DISC1 = TREE.parents[1] / "disc1/tree"


@pytest.mark.skipif(not (DISC1 / "ZMAP.BIN").is_file(), reason="disc 1 not unpacked")
def test_bin_patches_marker_in_place():
    out = insert.bin_patches(1, lambda d: TREE.parents[1] / f"disc{d}/tree", "marker")
    for rel, new in out.items():
        old = (DISC1 / rel).read_bytes()
        if rel.endswith(".LZD"):    # re-encoded: same decompressed size, still within the file's sectors
            assert len(insert.lzd.decompress(new)[0]) == len(insert.lzd.decompress(old)[0])
            assert -(-len(new) // 2048) <= -(-len(old) // 2048)
        else:
            assert len(new) == len(old)
    c = insert.lzd.decompress(out["TACTDATA/TCCMN.LZD"])[0]
    assert c[0x800CEA72 - 0x800C0468:][:9] == b"C0.abcde\0"  # TCCMN entry 0, 時増期丙: 8 bytes in place
    z = out["ZMAP.BIN"]
    assert z[0x8009125C - 0x800911B0:][:4] == b"Z1.a"     # ZMAP entry 1, 攻撃: 4 bytes in place

@pytest.mark.skipif(not (DISC1 / "ZMAP.BIN").is_file(), reason="disc 1 not unpacked")
def test_tccmn_rebuild():
    """Identity without texts; with the English, every name reads back through the header and offset tables, the
    fields after each name are unchanged, and battle-map names fit the 16-byte plate copy at 0x800BEAB0."""
    import struct
    dec = insert.lzd.decompress((DISC1 / "TACTDATA/TCCMN.LZD").read_bytes())[0]
    assert insert.tccmn_rebuild(dec, {}) == dec
    doc = dict(insert.bin_docs())["TCCMN"]
    texts = {int(e["id"].split("@")[1], 16) - 0x800C0468: (insert.codec.sjis_encode(e["jp"]),
                                                             insert.codec.sjis_encode(e["en"]))
             for e in doc["lines"] if e.get("en")}
    assert texts
    new = insert.tccmn_rebuild(dec, texts)

    def records(d):
        out = []
        for k in (3, 4):
            off, size = struct.unpack_from("<2I", d, 0x0C + 8 * k)
            total, n = struct.unpack_from("<2H", d, off)
            assert total == size and off % 4 == 0
            offs = struct.unpack_from(f"<{n}H", d, off + 4)
            for o, end in zip(offs, list(offs[1:]) + [size // 2]):
                rec = d[off + 2 * o:off + 2 * end]
                nl = rec.index(b"\0")
                out.append((k, off + 2 * o, rec[:nl], rec[(nl + 2) & ~1:]))
        return out

    old, got = records(dec), records(new)
    assert [r[3] for r in old] == [r[3] for r in got]
    s3 = struct.unpack_from("<I", dec, 0x0C + 8 * 3)[0]
    assert new[0x34:s3] == dec[0x34:s3] and new[:0x24] == dec[:0x24]  # sections 0-2 and their header entries
    for (k, o, jp, _), (_, _, name, _) in zip(old, got):
        assert name == texts.get(o, (jp, jp))[1]
        if k == 4:
            assert len(name) <= 15, name


def test_bin_patches_relocates_with_refs():
    """A string longer than its room moves and its references follow (INSERT_BINS keeps TCCMN out: phase 7)."""
    import os
    os.environ["INSERT_BINS"] = "ZMAP"
    try:
        plan = {}
        out = insert.bin_patches(1, lambda d: TREE.parents[1] / f"disc{d}/tree", "normal",
                                 {"ZMAP@8009125C": "Attack, everyone!!"}, plan)
    finally:
        del os.environ["INSERT_BINS"]
    z, new = out["ZMAP.BIN"], plan["ZMAP@8009125C"]
    off = new - 0x800911B0
    assert z[off:off + 19] == b"Attack, everyone!!\0"
    orig = (DISC1 / "ZMAP.BIN").read_bytes()
    words = [k for k in range(0, len(orig) - 3, 4) if orig[k:k + 4] == (0x8009125C).to_bytes(4, "little")]
    assert words and all(z[k:k + 4] == new.to_bytes(4, "little") for k in words)


def test_inline_copies_carry_the_whole_english():
    """Strings the code copies with an inlined fixed-size copy (sizeof the Japanese array: ZMAP's "council time" line,
    the stat labels) arrive whole: replay each copy on the patched binary, len(jp) + 1 bytes from the address its lui
    pair now builds, and find the English and its NUL."""
    if not (TREE / "ZMAP.BIN").exists():
        pytest.skip("disc 2 not unpacked")
    import codec
    out = insert.bin_patches(2, lambda d: TREE.parents[1] / f"disc{d}/tree", "normal")
    seen = 0
    for name, doc in insert.bin_docs():
        rel = insert.EXE_NAME[2] if name == "EXE" else insert.BIN_FILES[name]
        if name in insert.LZD_BINS or rel not in out:
            continue
        orig, new = (TREE / rel).read_bytes(), out[rel]
        base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
        for e in doc["lines"]:
            if e.get("status") == "unused" or not e.get("en"):
                continue
            for r in e.get("refs") or []:
                if not insert._inline_copy(orig, base, foff, r):
                    continue
                h, lo = (int(x, 16) for x in r.split("@")[1].split("+"))
                hi = struct.unpack_from("<I", new, h - base + foff)[0] & 0xFFFF
                low = struct.unpack_from("<h", new, lo - base + foff)[0]  # the immediate is the low half-word
                at = (hi << 16) + low - base + foff
                got = new[at:at + len(codec.sjis_encode(e["jp"])) + 1]
                assert b"\0" in got and got.split(b"\0")[0] == codec.sjis_encode(e["en"]), (e["id"], r, got)
                seen += 1
    assert seen >= 30
