"""VLZ codec (tools/vlzenc.py) and the gfx "vlz" group: synthetic round trip in Python, and (when disc 1 is
extracted) the EXE's own decoder on re-encoded game images and on the rebuilt GAMEOVER.DAT."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import vlzenc  # noqa: E402

TREE = ROOT / "work/disc1/tree"


def _header(w, h):
    """A VLZ2 header with a grey ramp CLUT and no streams yet (encode fills them in)."""
    hdr = bytearray(0x40)
    hdr[:4] = b"VLZ2"
    struct.pack_into("<3H", hdr, 0x14, w, h, 1)
    struct.pack_into("<I", hdr, 0x20, 0x40)
    for k in STREAM_KEYS:
        struct.pack_into("<I", hdr, k, 0x340)
    return bytes(hdr) + bytes(c for k in range(256) for c in (k, k, k))


STREAM_KEYS = vlzenc.STREAMS


def test_synthetic_roundtrip():
    w, h = 32, 16
    pix = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            pix[y * w + x] = (x * 7 + y * 3) % 256 if x < 12 else (x // 4) % 3   # raw, palette and repeat blocks
    enc, nhist = vlzenc.encode(_header(w, h), bytes(pix))
    assert vlzenc.decode(enc)[2] == bytes(pix)
    assert nhist < (w // 4) * (h // 4)       # repeated blocks became refs


@pytest.mark.skipif(not (TREE / "KAKU").exists(), reason="disc 1 not extracted")
def test_game_images_reencode_through_the_exe_decoder():
    from vlz import Decoder
    dec = Decoder()
    for rel in ("KAKU/KSSTATE.VLY", "KAKU/KSSTATE2.VLY", "PUPPET/HMK_NAI.VLY"):
        blob = (TREE / rel).read_bytes()
        _, _, pix, _ = vlzenc.decode(blob)
        assert dec.decode(blob)[2] == pix, rel                    # the Python decoder is the EXE's
        enc, nh = vlzenc.encode(blob, pix)
        assert dec.decode(enc)[2:] == dec.decode(blob)[2:], rel    # same pixels and CLUT
        assert len(enc) <= vlzenc.block_size(blob) and nh <= vlzenc.history(blob), rel
        if vlzenc.uad(blob):                                      # the UAD (sprite-rect) table rides along (bug 3)
            (a, n), (b, m) = vlzenc.uad(blob), vlzenc.uad(enc)
            assert enc[b:b + m] == blob[a:a + n] and b % 4 == 0, rel
        keys = (0x20, 0x24, 0x28, 0x2C, 0x30, 0x34, 0x38) + ((0x3C, 0x44) if enc[:4] == b"VLZ3" else ())
        offs = [struct.unpack_from("<I", enc, k)[0] for k in keys]
        assert all(o % 4 == 0 for o in offs) and len(enc) % 4 == 0, rel             # sections 4-aligned


@pytest.mark.skipif(not (TREE / "OPENING").exists(), reason="disc 1 not extracted")
def test_vlz_group_rebuilds_gameover():
    from vlz import Decoder
    orig = (TREE / "OPENING/GAMEOVER.DAT").read_bytes()
    assert gfx.vlz_pack(orig, {}) == orig                         # no edits: the pack comes back byte for byte
    new = gfx.vlz_patch(TREE)["OPENING/GAMEOVER.DAT"]
    assert gfx.verify_vlz("OPENING/GAMEOVER.DAT", orig, new) == []
    dec = Decoder()
    for (o, e), (o2, e2) in zip(gfx.vlz_entries(orig), gfx.vlz_entries(new)):
        a, b = dec.decode(orig[o:e]), dec.decode(new[o2:e2])
        assert a[:2] == b[:2] and a[3] == b[3]                    # same size and CLUT on the EXE's decoder
        assert a[2] != b[2]                                       # every card relettered
    assert gfx.verify_vlz("OPENING/GAMEOVER.DAT", orig, new + bytes(len(orig)))   # growth is caught
