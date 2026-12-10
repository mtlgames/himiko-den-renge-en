"""Encode 'DVE ' images (the CHM image codec) so redrawn graphics can go back on the disc.

Format (decoder EXE 0x8002D784, docs/re/graphics.md §DVE format):
  header 16 bytes: 'DVE ' (byte 3 ' ' = compressed; anything else = raw copy, 8-bit only), u16 w, u16 h,
  u16 mode (0 = 4-bit, else 8-bit), u16 ncol, 4 bytes kept from the original; CLUT ncol x u16 big-endian;
  then per row: mask ops, then the row's literals. A row is w/2 units (4-bit: a byte = 2 pixels; 8-bit: a
  little-endian halfword = 2 pixels). The mask (w/2 bytes in scratchpad, zero at the start, kept between rows)
  says per unit: 0 = take a literal from the stream (4-bit literals are stored nibble-swapped) and put it in the
  cache slot after the last one (slots 1..255, wrapping to 1), else = repeat cache slot m. Mask ops change the
  mask: op byte (kind << 6) | (n - 1): kind 0 skips n units, kind 1 XORs n units with one stream byte,
  kind 2 XORs n units with b, b+1, .. (one stream byte), kind 3 XORs n units with n stream bytes.

    python -X utf8 tools/dve.py test FILE..            decode -> encode -> decode every DVE block in FILE (unicorn)
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _ops(prev, new):
    """Mask-delta ops turning mask prev into new."""
    out = bytearray()
    n = len(new)
    k = 0
    while k < n:
        if prev[k] == new[k]:
            j = k
            while j < n and j - k < 64 and prev[j] == new[j]:
                j += 1
            out.append(j - k - 1)
        else:
            j = k
            # a changed run; swallow single unchanged units inside it (1 byte each instead of 2 for a skip+op)
            while j < n and j - k < 64 and (prev[j] != new[j] or (j + 1 < n and prev[j + 1] != new[j + 1])):
                j += 1
            delta = bytes(prev[i] ^ new[i] for i in range(k, j))
            if len(set(delta)) == 1:            # kind 1: one byte XORed into the whole run
                out += bytes((0x40 | (j - k - 1), delta[0]))
            else:                               # kind 3: one byte per unit
                out.append(0xC0 | (j - k - 1))
                out += delta
        k = j
    return out


def encode(w, h, mode, clut, raw, tail=b"\x01\x00\x00\x01"):
    """raw = the decoded pixel bytes (4-bit packed, low nibble = left pixel; or 8-bit), w*h*bpp/8 bytes.
    Returns a 'DVE ' block."""
    if w % 2:
        raise ValueError("DVE width must be even")
    eight = mode != 0
    ub = 2 if eight else 1                      # bytes per unit
    units = w // 2
    rowb = units * ub
    if len(raw) != rowb * h:
        raise ValueError("raw size %d != %d" % (len(raw), rowb * h))
    out = bytearray(b"DVE " + struct.pack("<4H", w, h, mode, len(clut)) + bytes(tail[:4]))
    for c in clut:
        out += struct.pack(">H", c)
    cache = [None] * 256
    where = {}                                  # value -> set of slots holding it
    nxt = 1
    mask = bytearray(units)
    for y in range(h):
        row = raw[y * rowb:(y + 1) * rowb]
        new = bytearray(units)
        lits = bytearray()
        for k in range(units):
            v = row[k * ub:(k + 1) * ub]
            v = v[0] if not eight else (v[0] | v[1] << 8)
            m = mask[k]
            if m and cache[m] == v:
                new[k] = m
                continue
            s = where.get(v)
            if s:
                new[k] = min(s)
                continue
            # literal into slot nxt
            old = cache[nxt]
            if old is not None:
                where[old].discard(nxt)
                if not where[old]:
                    del where[old]
            cache[nxt] = v
            where.setdefault(v, set()).add(nxt)
            nxt = nxt + 1 if nxt < 255 else 1
            if eight:
                lits += struct.pack("<H", v)
            else:
                lits.append(((v >> 4) | (v << 4)) & 0xFF)
        out += _ops(mask, new)
        out += lits
        mask = new
    return bytes(out)


def decode_raw(blob):
    """(w, h, mode, clut, raw) through the game's decoder (unicorn, tools/vlz.py)."""
    import vlz
    global _DEC
    try:
        _DEC
    except NameError:
        _DEC = vlz.Decoder()
    w, h, mode, ncol = struct.unpack_from("<4H", blob, 4)
    size = w * h * (8 if mode else 4) // 8
    raw = _DEC.call(vlz.DVE_DECODE, blob, size, vlz.CLUT_OUT)
    clut = list(struct.unpack("<%dH" % ncol, _DEC.rd(vlz.CLUT_OUT, ncol * 2)))
    return w, h, mode, clut, raw


def blocks(data):
    i = data.find(b"DVE ")
    while i >= 0:
        w, h, mode, ncol = struct.unpack_from("<4H", data, i + 4)
        if 0 < w <= 1024 and 0 < h <= 512 and ncol in (16, 256) and w % 2 == 0:
            yield i
        i = data.find(b"DVE ", i + 4)


def test(files):
    bad = n = grown = 0
    for f in files:
        data = Path(f).read_bytes()
        for off in blocks(data):
            blob = data[off:off + 0x80000]
            w, h, mode, clut, raw = decode_raw(blob)
            enc = encode(w, h, mode, clut, raw, blob[12:16])
            w2, h2, m2, clut2, raw2 = decode_raw(enc)
            n += 1
            if (w2, h2, m2, clut2, raw2) != (w, h, mode, clut, raw):
                bad += 1
                print("MISMATCH %s @%#x %dx%d mode %d" % (f, off, w, h, mode))
            grown += len(enc)
    print("%d blocks, %d mismatches, %d bytes encoded" % (n, bad, grown))
    return 1 if bad or not n else 0


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "test":
        sys.exit(test(sys.argv[2:]))
    print(__doc__)
    sys.exit(2)
