"""Recon helper for Himiko-den Renge: one address space over the EXE and an overlay.

    python -X utf8 tools/re.py dis ADDR [COUNT] [--ovl EVENT.BIN]
    python -X utf8 tools/re.py words ADDR COUNT [--ovl EVENT.BIN]     # 32-bit words (jump tables)
    python -X utf8 tools/re.py jt ADDR COUNT [--ovl EVENT.BIN]        # jump table: index -> target, grouped
    python -X utf8 tools/re.py xref TARGET [--ovl EVENT.BIN]          # jal / lui+addiu pairs / pointer words

The EXE (SLPS_018.90) loads at 0x80010000 (file offset 0x800). Every *.BIN overlay (EVENT, ZMAP, TACT, KAKU,
OPENING, STAFF) loads at OVL_BASE 0x800911B0 (docs/re/code.md). Files come from work/disc1/tree.
"""
import argparse
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
TREE = ROOT / "work" / "disc1" / "tree"
EXE_BASE = 0x80010000
OVL_BASE = 0x800911B0


class Space:
    def __init__(self, ovl=None):
        exe = (TREE / "SLPS_018.90").read_bytes()[0x800:]
        self.segs = [(EXE_BASE, exe)]
        if ovl:
            self.segs.append((OVL_BASE, (TREE / ovl).read_bytes()))

    def seg(self, addr):
        for base, data in self.segs:
            if base <= addr < base + len(data):
                return base, data
        raise SystemExit(f"address {addr:08X} is outside the EXE and the overlay")

    def read(self, addr, n):
        base, data = self.seg(addr)
        return data[addr - base:addr - base + n]

    def word(self, addr):
        return struct.unpack("<I", self.read(addr, 4))[0]


def cs():
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
    return md


def dis(sp, addr, count):
    md = cs()
    for i in md.disasm(sp.read(addr, count * 4), addr):
        print(f"{i.address:08X}  {i.mnemonic:8} {i.op_str}")


def jt(sp, addr, count):
    groups = {}
    for i in range(count):
        groups.setdefault(sp.word(addr + 4 * i), []).append(i)
    for tgt, idx in sorted(groups.items()):
        print(f"{tgt:08X}  " + " ".join(f"{x:02X}" for x in idx))


def xref(sp, target):
    md = cs()
    for base, data in sp.segs:
        n = len(data) // 4
        words = struct.unpack(f"<{n}I", data[:n * 4])
        for k, w in enumerate(words):
            a = base + 4 * k
            if w == target:
                print(f"{a:08X} pointer word")
            if w >> 26 == 3 and ((w & 0x3FFFFFF) << 2 | 0x80000000) == target:
                print(f"{a:08X} jal")
            if w >> 26 == 0xF:  # lui
                rt, hi = (w >> 16) & 31, w & 0xFFFF
                for j in range(1, 17):
                    if k + j >= n:
                        break
                    w2 = words[k + j]
                    op, rs = w2 >> 26, (w2 >> 21) & 31
                    if rs == rt and op in (0x09, 0x0D, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B):
                        lo = w2 & 0xFFFF
                        val = (hi << 16) | lo if op == 0x0D else ((hi << 16) + (lo - 0x10000 if lo & 0x8000 else lo)) & 0xFFFFFFFF
                        if val == target:
                            print(f"{a:08X} lui pair, low half at {base + 4 * (k + j):08X}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dis", "words", "jt", "xref"])
    ap.add_argument("addr")
    ap.add_argument("count", nargs="?", type=int, default=32)
    ap.add_argument("--ovl", help="overlay file in work/disc1/tree, e.g. EVENT.BIN")
    a = ap.parse_args()
    sp = Space(a.ovl)
    addr = int(a.addr, 16)
    if a.cmd == "dis":
        dis(sp, addr, a.count)
    elif a.cmd == "words":
        for i in range(a.count):
            print(f"{addr + 4 * i:08X}  {sp.word(addr + 4 * i):08X}")
    elif a.cmd == "jt":
        jt(sp, addr, a.count)
    else:
        xref(sp, addr)


if __name__ == "__main__":
    sys.exit(main())
