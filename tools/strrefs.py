"""How code reaches each Shift-JIS string in the EXE and overlays: lui/addiu pairs, pointer words, or nothing found.

    python -X utf8 tools/strrefs.py [FILE ...] [--tsv out.tsv]
For every kana run (tools/sjscan.py) it backs up to the C-string start (after the previous NUL) and searches the
EXE + that overlay for references (tools/recon.py rules). Prints a per-file summary; --tsv lists every string.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recon  # noqa: E402
import sjscan  # noqa: E402

FILES = ["SLPS_018.90", "EVENT.BIN", "ZMAP.BIN", "TACT.BIN", "KAKU.BIN", "OPENING.BIN", "GRED.BIN", "STAFF.BIN"]


def ref_index(sp):
    """addr -> set of ref kinds, over every segment."""
    refs = {}
    for base, data in sp.segs:
        n = len(data) // 4
        words = struct.unpack(f"<{n}I", data[:n * 4])
        for k, w in enumerate(words):
            if 0x80010000 <= w < 0x80200000:
                refs.setdefault(w, set()).add("ptr")
            if w >> 26 == 0xF:
                rt, hi = (w >> 16) & 31, w & 0xFFFF
                for j in range(1, 17):
                    if k + j >= n:
                        break
                    w2 = words[k + j]
                    op, rs = w2 >> 26, (w2 >> 21) & 31
                    if rs == rt and op in (0x09, 0x0D, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B):
                        lo = w2 & 0xFFFF
                        v = (hi << 16) | lo if op == 0x0D else ((hi << 16) + (lo - 0x10000 if lo & 0x8000 else lo)) & 0xFFFFFFFF
                        refs.setdefault(v, set()).add("lui")
                        break
    return refs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", default=FILES)
    ap.add_argument("--tsv")
    a = ap.parse_args()
    out = []
    for f in a.files:
        exe = f.startswith("SLPS")
        sp = recon.Space(None if exe else f)
        base, data = sp.segs[0] if exe else sp.segs[1]
        refs = ref_index(sp)
        seen = set()
        counts = {}
        for off, s in sjscan.runs(data):
            st = off
            while st > 0 and data[st - 1] != 0 and off - st < 512:
                st -= 1
            if st in seen:
                continue
            seen.add(st)
            addr = base + st
            kind = "+".join(sorted(refs.get(addr, set()))) or "none"
            counts[kind] = counts.get(kind, 0) + 1
            out.append((f, f"{addr:08X}", kind, s))
        print(f, counts)
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8", newline="\n") as fh:
            for r in out:
                fh.write("\t".join(r) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
