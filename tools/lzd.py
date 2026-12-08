"""TACTDATA/*.LZD codec (verified: all 317 files on disc 1 decompress consuming every byte; outputs are TIMs).

Format: u32 decompressed size, then groups of a flag byte (bit 0 first) and 8 items:
  bit 1 = literal byte; bit 0 = 2-byte back-reference (a, b): length = (a & 15) + 3,
  distance = b | (a & 0xF0) << 4 (1..4095 back from the output end; before the start reads as 0).

    python -X utf8 tools/lzd.py FILE.LZD OUT.bin
"""
import struct
import sys


def decompress(d):
    n = struct.unpack_from("<I", d, 0)[0]
    i, out = 4, bytearray()
    while len(out) < n:
        fl = d[i]
        i += 1
        for b in range(8):
            if len(out) >= n:
                break
            if (fl >> b) & 1:
                out.append(d[i])
                i += 1
            else:
                a, c = d[i], d[i + 1]
                i += 2
                ln, dist = (a & 15) + 3, c | ((a & 0xF0) << 4)
                for _ in range(ln):
                    p = len(out) - dist
                    out.append(out[p] if p >= 0 else 0)
    return bytes(out), i


def compress(data):
    """Greedy encoder (window 4095, length 3..18). Round-trips through decompress(); not byte-identical."""
    out = bytearray(struct.pack("<I", len(data)))
    i, n = 0, len(data)
    while i < n:
        flag_pos = len(out)
        out.append(0)
        fl = 0
        for b in range(8):
            if i >= n:
                break
            best_len, best_dist = 0, 0
            lo = max(0, i - 4095)
            maxlen = min(18, n - i)
            if maxlen >= 3:
                j = data.rfind(data[i:i + 3], lo, i + 2)
                while j >= lo:
                    ln = 3
                    while ln < maxlen and data[j + ln] == data[i + ln]:
                        ln += 1
                    if ln > best_len:
                        best_len, best_dist = ln, i - j
                        if ln == maxlen:
                            break
                    j = data.rfind(data[i:i + 3], lo, j + 2)
            if best_len >= 3:
                out += bytes(((best_len - 3) | ((best_dist >> 4) & 0xF0), best_dist & 0xFF))
                i += best_len
            else:
                fl |= 1 << b
                out.append(data[i])
                i += 1
        out[flag_pos] = fl
    return bytes(out)


if __name__ == "__main__":
    raw, _ = decompress(open(sys.argv[1], "rb").read())
    open(sys.argv[2], "wb").write(raw)
