"""VLZ2/VLZ3 codec in Python: decode (to check the format against the EXE) and encode (to put redrawn images back).

Format (decoder EXE 0x8001B330, docs/re/graphics.md §VLZ format). Header: magic, u16 w at 0x14, h at 0x16,
u16 at 0x18 (0 = CLUT entries 0, 16, .., 240 forced to 0 = transparent), then u32 offsets from the header start:
0x20 CLUT (RGB888; VLZ2 256 entries, VLZ3 u16 count at 0x50; a colour that maps to 0 becomes 1),
0x24 literal bytes, 0x28 bit stream A, 0x2C u16 LE refs, 0x30 bit stream C, 0x34 bit stream B, 0x38 2-bit stream.
VLZ3 adds 0x44 (an STP bit stream over the CLUT, 0 = none), four u16 at 0x48..0x4E (kept as they are) and 0x3C
(a "UAD\0" table the decoder skips but KAKU reads: its sprite rects; 0 = none; kept byte for byte, see uad()).
Bit streams are MSB first; the 2-bit stream reads bits 7-6 first.

Per 4x4 block, rows of blocks left to right:
  A = 1: a new block, appended to the history list. B = 0: 16 literal bytes (4 rows of 4). B = 1: C = 1 reads a
         4-byte palette from the literals (C = 0 keeps the last one), then 4 literal bytes, one per row, 2 bits a
         pixel, leftmost pixel in bits 7-6.
  A = 0: copy history block r, chosen by a 2-bit code: 0 = the last r, 1 = the r before it, 2 = last r + 1,
         3 = a u16 from the refs stream.

    python -X utf8 tools/vlzenc.py test [FILE..]     decode every VLZ block (Python vs unicorn), re-encode, compare
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STREAMS = (0x24, 0x28, 0x2C, 0x30, 0x34, 0x38)


class _Bits:
    def __init__(self, data, pos, width=1):
        self.d, self.p, self.w = data, pos, width
        self.sh = 8 - width

    def get(self):
        v = (self.d[self.p] >> self.sh) & ((1 << self.w) - 1)
        self.sh -= self.w
        if self.sh < 0:
            self.sh = 8 - self.w
            self.p += 1
        return v

    def end(self):
        return self.p + (self.sh != 8 - self.w)


def decode(blob):
    """Returns (w, h, pixels bytes, stream ends dict offset->end) for the block at blob[0]."""
    w, h = struct.unpack_from("<2H", blob, 0x14)
    off = {k: struct.unpack_from("<I", blob, k)[0] for k in STREAMS}
    lit = off[0x24]
    refs = off[0x2C]
    A, B, C = _Bits(blob, off[0x28]), _Bits(blob, off[0x34]), _Bits(blob, off[0x30])
    T = _Bits(blob, off[0x38], 2)
    out = bytearray(w * h)
    hist = []
    pal = [0, 0, 0, 0]
    last = prev = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            if A.get():
                hist.append((bx, by))
                if not B.get():
                    rows = [blob[lit + 4 * r:lit + 4 * r + 4] for r in range(4)]
                    lit += 16
                else:
                    if C.get():
                        pal = list(blob[lit:lit + 4])
                        lit += 4
                    rows = []
                    for r in range(4):
                        b = blob[lit + r]
                        rows.append(bytes(pal[(b >> s) & 3] for s in (6, 4, 2, 0)))
                    lit += 4
            else:
                code = T.get()
                if code == 0:
                    v = last
                elif code == 1:
                    v = prev
                elif code == 2:
                    v = last + 1
                else:
                    v = blob[refs] | blob[refs + 1] << 8
                    refs += 2
                prev, last = last, v
                sx, sy = hist[v]
                rows = [out[(sy + r) * w + sx:(sy + r) * w + sx + 4] for r in range(4)]
            for r in range(4):
                out[(by + r) * w + bx:(by + r) * w + bx + 4] = rows[r]
    ends = {0x24: lit, 0x2C: refs, 0x28: A.end(), 0x34: B.end(), 0x30: C.end(), 0x38: T.end()}
    return w, h, bytes(out), ends


class _Writer:
    def __init__(self, width=1):
        self.w, self.out, self.n = width, bytearray(), 0

    def put(self, v):
        if self.n % (8 // self.w) == 0:
            self.out.append(0)
        self.out[-1] |= v << (8 - self.w * (self.n % (8 // self.w) + 1))
        self.n += 1


def encode_streams(w, h, pix):
    """pix = w*h 8-bit indices. Returns (streams dict offset->bytes, new-block count)."""
    if w % 4 or h % 4:
        raise ValueError("VLZ size must be a multiple of 4")
    A, B, C, T = _Writer(), _Writer(), _Writer(), _Writer(2)
    lit, refs = bytearray(), bytearray()
    seen = {}
    pal = None
    last = prev = 0
    nhist = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            rows = [bytes(pix[(by + r) * w + bx:(by + r) * w + bx + 4]) for r in range(4)]
            key = b"".join(rows)
            if key in seen:
                v = seen[key]
                A.put(0)
                if v == last:
                    T.put(0)
                elif v == prev:
                    T.put(1)
                elif v == last + 1:
                    T.put(2)
                else:
                    T.put(3)
                    refs += struct.pack("<H", v)
                prev, last = last, v
                continue
            A.put(1)
            seen[key] = nhist
            nhist += 1
            cols = sorted(set(key))
            if len(cols) > 4:
                B.put(0)
                lit += key
                continue
            B.put(1)
            if pal is not None and set(cols) <= set(pal):
                C.put(0)
            else:
                C.put(1)
                pal = (cols + [cols[0]] * 4)[:4]
                lit += bytes(pal)
            ix = {c: pal.index(c) for c in cols}
            for r in rows:
                lit.append(ix[r[0]] << 6 | ix[r[1]] << 4 | ix[r[2]] << 2 | ix[r[3]])
    if nhist > 0xFFFF:
        raise ValueError("too many blocks")
    return {0x28: bytes(A.out), 0x34: bytes(B.out), 0x30: bytes(C.out), 0x38: bytes(T.out),
            0x2C: bytes(refs), 0x24: bytes(lit)}, nhist


def uad(blob):
    """(offset, length) of the block's "UAD\\0" table (header 0x3C, VLZ2 and VLZ3; 0 or no magic = none), or None.
    The EXE's decoder never reads it; KAKU does (sprite rects of its duel HUD), and dropping it lost the whole HUD
    in game (status session 50, bug 3). Length: big-endian u16 at +10 (checked on all 1470 tables of the 3 discs:
    each ends at the next section, the file end, the next VLZ block or zero padding)."""
    at, = struct.unpack_from("<I", blob, 0x3C)
    if not at or blob[at:at + 4] != b"UAD\0":
        return None
    return at, struct.unpack_from(">H", blob, at + 10)[0]


def block_size(blob):
    """Bytes the VLZ block at blob[0] spans (header, CLUT, every stream, UAD table)."""
    _, _, _, ends = decode(blob)
    clut, = struct.unpack_from("<I", blob, 0x20)
    v3 = blob[:4] == b"VLZ3"
    ncol = struct.unpack_from("<H", blob, 0x50)[0] if v3 else 256
    stp = struct.unpack_from("<I", blob, 0x44)[0] if v3 else 0
    u = uad(blob)
    end = max(max(ends.values()), clut + 3 * ncol, stp + (ncol + 7) // 8 if stp else 0, sum(u) if u else 0)
    return end + -end % 4                     # blocks end 4-aligned (encode pads the same way)


def encode(orig, pix):
    """Re-encode pix (w*h indices, same size and CLUT as orig) into a VLZ block built on orig's header, CLUT, UAD
    table and (VLZ3) STP stream, in the originals' order: header (up to the first offset), CLUT, the streams, UAD,
    STP."""
    w, h = struct.unpack_from("<2H", orig, 0x14)
    v3 = orig[:4] == b"VLZ3"
    ncol = struct.unpack_from("<H", orig, 0x50)[0] if v3 else 256
    clut, = struct.unpack_from("<I", orig, 0x20)
    stp = struct.unpack_from("<I", orig, 0x44)[0] if v3 else 0
    u = uad(orig)
    first = min([struct.unpack_from("<I", orig, k)[0] for k in STREAMS] + [clut] + ([stp] if stp else [])
                + ([u[0]] if u else []))
    streams, nhist = encode_streams(w, h, pix)

    # Every section starts on a 4-byte boundary and the block ends on one, as in every original (1965 blocks).
    def align(buf):
        buf += bytes(-len(buf) % 4)
    out = bytearray(orig[:first])
    align(out)
    struct.pack_into("<I", out, 0x20, len(out))
    out += orig[clut:clut + 3 * ncol]
    for k in (0x28, 0x34, 0x30, 0x38, 0x2C, 0x24):
        align(out)
        struct.pack_into("<I", out, k, len(out))
        out += streams[k]
    if u:
        align(out)
        struct.pack_into("<I", out, 0x3C, len(out))
        out += orig[u[0]:u[0] + u[1]]
    if stp:
        align(out)
        struct.pack_into("<I", out, 0x44, len(out))
        out += orig[stp:stp + (ncol + 7) // 8]
    align(out)
    return bytes(out), nhist


def history(blob):
    """Number of new blocks (history entries) the decoder records for this block."""
    w, h = struct.unpack_from("<2H", blob, 0x14)
    A = _Bits(blob, struct.unpack_from("<I", blob, 0x28)[0])
    return sum(A.get() for _ in range((w // 4) * (h // 4)))


def _files(args):
    if args:
        return [Path(a) for a in args]
    tree = ROOT / "work/disc1/tree"
    return sorted(p for p in tree.rglob("*") if p.is_file() and p.suffix.upper() in (".VLY", ".DAT", ".PCK", ".BIN")
                  and p.stat().st_size < 8 << 20)


def test(args):
    from vlz import Decoder, scan
    dec = Decoder()
    n = bad = grow = 0
    for f in _files(args):
        data = f.read_bytes()
        for off, _, w, h in scan(data):
            blob = data[off:]
            try:
                pw, ph, pix, _ = decode(blob)
            except (IndexError, ValueError):
                continue                       # a false magic hit
            uw, uh, upix, uclut = dec.decode(blob)
            if pix != upix:
                print(f"{f.name}@{off:#x}: python decode differs from the EXE")
                bad += 1
                continue
            enc, nh = encode(blob, pix)
            ew, eh, epix, eclut = dec.decode(enc)
            n += 1
            if epix != pix or eclut != uclut:
                print(f"{f.name}@{off:#x}: re-encode differs")
                bad += 1
            size = block_size(blob)
            if len(enc) > size or nh > history(blob):
                grow += 1
                print(f"{f.name}@{off:#x} {w}x{h}: {size} -> {len(enc)} bytes, history {history(blob)} -> {nh}")
    print(f"{n} blocks, {bad} bad, {grow} larger")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        sys.exit(test(sys.argv[2:]))
    print(__doc__)
