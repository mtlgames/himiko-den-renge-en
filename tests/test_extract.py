"""Phase 4: text codecs (synthetic) and the whole extraction (roundtrip + coverage + script/ matches the discs)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import codec  # noqa: E402


def test_eve_codec_table_sjis_and_wide():
    raw = bytes([0x55, 0x82, 0xA2, 0x52, 0x88, 0x9F, 0x0D, 0x40, 0x21, 0x15])  # お い(pair) い 亜 \n ！ ! {wait}
    text, wide = codec.eve_decode(raw)
    assert text == "おいい亜\n！!{wait}" and wide == "1"
    assert codec.eve_encode(text, wide) == raw
    assert codec.eve_encode(text) == bytes([0x55, 0x52, 0x52, 0x88, 0x9F, 0x0D, 0x40, 0x21, 0x15])


def test_eve_codec_escapes():
    raw = bytes([0x13, 0x44, 0x13, 0x49, 0x13, 0xA2, 0x13, 0x30, 0x12, 0x09, 0x20, 0xFD])
    text, wide = codec.eve_decode(raw)
    assert text == "DI｢{13:30}{12}{09} [FD]" and not wide
    assert codec.eve_encode(text) == raw


def test_eve_codec_rejects_unknown():
    with pytest.raises(ValueError):
        codec.eve_encode("{nope}")
    with pytest.raises(ValueError):
        codec.eve_encode("€")


def test_ranges():
    assert codec.ranges([0, 1, 2, 5, 7, 8]) == "0-2,5,7-8"
    assert codec.unranges("0-2,5,7-8") == {0, 1, 2, 5, 7, 8}


def test_sjis_codec():
    raw = b"%s\x8f\xe9{x}[y]\x0d\x12\x83\x41\xb1\x15\xff"
    text = codec.sjis_decode(raw)
    assert text == "%s城{7B}x{7D}{5B}y{5D}\n{12}アｱ{wait}[FF]"
    assert codec.sjis_encode(text) == raw
    assert codec.sjis_valid(raw[:-1]) and not codec.sjis_valid(raw)


def test_no_exe_ref_into_overlay_table():
    """The EXE overlay table's entry words are code addresses, never text refs: repointing STAFF's (0x800529C4,
    taken for TACT@800911E8) hung the disc-1 staff roll (session 48)."""
    import json
    import extract
    for p in (ROOT / "script/bin").glob("*.json"):
        for e in json.loads(p.read_text(encoding="utf-8"))["lines"]:
            for r in e.get("refs", []):
                if r.startswith("exe:"):
                    a = int(r.split("@")[1].split("+")[0], 16)
                    assert a not in extract.EXE_NOT_REFS, (e["id"], r)


TREES = [ROOT / "work/build" / f"disc{d}" / "tree" for d in (1, 2, 3)]


@pytest.mark.skipif(not all(t.is_dir() for t in TREES), reason="discs not unpacked (python -X utf8 build.py)")
def test_script_matches_discs_roundtrip_and_coverage():
    import extract
    errs = extract.check()
    assert not errs, "\n".join(errs[:20])
