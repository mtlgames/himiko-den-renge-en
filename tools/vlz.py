"""Decode VLZ2/VLZ3 images (the game's 4x4-block image codec) by running the EXE's own decoder in unicorn.

The decoder is at 0x8001B330 in SLPS_018.90: a0 = VLZ header, a1 = output (8-bit indices, stride = width).
It writes the 256-colour CLUT (PS1 15-bit) to 0x8001BAC0. See docs/re/graphics.md.

    python -X utf8 tools/vlz.py FILE [--off HEX] --png out.png      decode one VLZ block
    python -X utf8 tools/vlz.py FILE --scan                         list VLZ blocks in a file
"""
import argparse
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_PC

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "work/disc1/tree/SLPS_018.90"
DECODE = 0x8001B330
CLUT = 0x8001BAC0
DATA = 0x80100000
OUT = 0x80180000
STOP = 0x80001000
DVE_DECODE = 0x8002D784  # (a0 = 'DVE ' block, a1 = pixels out, a2 = CLUT out); caller: EVENT.BIN 0x800A3610
CLUT_OUT = 0x801F0000
MAGICS = (b"VLZ2", b"VLZ3")


def to_rgb(c):
    return ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3)


class Decoder:
    def __init__(self):
        self.uc = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_LITTLE_ENDIAN)
        # unicorn translates kseg0 (0x80000000) to physical 0: map RAM there, write through phys()
        self.uc.mem_map(0, 0x200000)
        self.uc.mem_map(0x1F800000, 0x1000)
        exe = EXE.read_bytes()
        t_addr, t_size = struct.unpack_from("<2I", exe, 0x18)
        self.exe = exe[0x800:0x800 + t_size]
        self.t_addr = t_addr

    def wr(self, a, b):
        self.uc.mem_write(a & 0x1FFFFFFF, b)

    def rd(self, a, n):
        return bytes(self.uc.mem_read(a & 0x1FFFFFFF, n))

    def call(self, func, blob, out_size, a2=0):
        """Run func(a0=blob copy, a1=OUT, a2) on a fresh EXE image; returns OUT bytes."""
        uc = self.uc
        self.wr(self.t_addr, self.exe)  # fresh EXE state (decoders keep globals there)
        # time-slice limit: the VLZ decoder yields through a callback (0x8001BAB8) once it runs past it
        self.wr(0x8001BAB4, b"\xff\xff\xff\xff")
        self.wr(DATA, bytes(blob[:0x80000]))
        self.wr(OUT, b"\xcd" * out_size)
        uc.reg_write(UC_MIPS_REG_A0, DATA)
        uc.reg_write(UC_MIPS_REG_A1, OUT)
        uc.reg_write(UC_MIPS_REG_A2, a2)
        uc.reg_write(UC_MIPS_REG_RA, STOP)
        uc.reg_write(UC_MIPS_REG_SP, 0x801FF000)
        uc.emu_start(func, STOP, count=50_000_000)
        if uc.reg_read(UC_MIPS_REG_PC) != STOP:
            raise RuntimeError("decoder did not return")
        return self.rd(OUT, out_size)

    def decode(self, blob):
        """blob starts at a VLZ header. Returns (w, h, 8-bit indices, clut list of 256 u16)."""
        if blob[:4] not in MAGICS:
            raise ValueError("not VLZ")
        w, h = struct.unpack_from("<2H", blob, 0x14)
        pix = self.call(DECODE, blob, w * h)
        clut = list(struct.unpack("<256H", self.rd(CLUT, 512)))
        return w, h, pix, clut

    def decode_dve(self, blob):
        """blob starts at 'DVE '. Returns (w, h, 8-bit indices, clut). 4-bit images are unpacked to 8-bit."""
        if blob[:4] not in (b"DVE ", b"DVEB"):
            raise ValueError("not DVE")
        w, h, mode, ncol = struct.unpack_from("<4H", blob, 4)
        bpp = 4 if ncol <= 16 else 8
        size = w * h * bpp // 8
        if blob[:4] == b"DVEB":  # uncompressed: 16-byte header, CLUT, pixels (sizes checked on EVCGDATA)
            clut = list(struct.unpack_from(">%dH" % ncol, blob, 16))  # big-endian, like DVE's stored CLUT
            pix = bytes(blob[16 + ncol * 2:16 + ncol * 2 + size])
            if bpp == 4:
                pix = bytes(v for b in pix for v in (b & 15, b >> 4))
            return w, h, pix, clut + [0] * (256 - len(clut))
        pix = self.call(DVE_DECODE, blob, size, CLUT_OUT)
        clut = list(struct.unpack("<%dH" % ncol, self.rd(CLUT_OUT, ncol * 2)))
        if bpp == 4:
            pix = bytes(v for b in pix for v in (b & 15, b >> 4))
        return w, h, pix, clut + [0] * (256 - len(clut))


def to_png(w, h, pix, clut, path):
    from PIL import Image
    im = Image.frombytes("P", (w, h), pix)
    pal = []
    for c in clut:
        pal += to_rgb(c)
    im.putpalette(pal)
    im.convert("RGB").save(path)


def scan(data):
    out = []
    for m in MAGICS:
        i = data.find(m)
        while i >= 0:
            w, h = struct.unpack_from("<2H", data, i + 0x14)
            if 0 < w <= 1024 and 0 < h <= 512:
                out.append((i, m.decode(), w, h))
            i = data.find(m, i + 4)
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--off", default="0")
    ap.add_argument("--png")
    ap.add_argument("--scan", action="store_true")
    a = ap.parse_args()
    data = Path(a.file).read_bytes()
    if a.scan:
        for off, m, w, h in scan(data):
            print(f"{off:#08x} {m} {w}x{h}")
        return 0
    w, h, pix, clut = Decoder().decode(data[int(a.off, 16):])
    print(f"{w}x{h}")
    if a.png:
        to_png(w, h, pix, clut, a.png)
    return 0


if __name__ == "__main__":
    sys.exit(main())
