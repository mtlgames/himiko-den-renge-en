"""Static graphics sweep: render every image in an extracted disc tree to PNG, with an index.

Finds VLZ2/VLZ3 and 'DVE ' blocks anywhere inside every file (CHM archives, VLY, DAT, PCK, BIN) and decodes them
with the EXE's own decoders (tools/vlz.py); decodes standard TIM files. Every file with no decodable image is
printed with the reason, never dropped silently.

    python -X utf8 tools/gfxsweep.py work/disc1/tree --out work/gfx/sweep [--only CHM,VLY]
Writes OUT/<path>__<offset>.png and OUT/index.tsv (file, offset, kind, w, h, png).
"""
import argparse
import os
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lzd  # noqa: E402
import vlz  # noqa: E402

SKIP_EXT = {".XA": "audio", ".STR": "FMV", ".WAV": "audio", ".VB": "audio samples", ".SVH": "audio header",
            ".EVE": "script (text, not graphics)", ".CNF": "boot config"}


def tim_decode(d):
    """Standard PS1 TIM -> (w, h, rgb bytes) or None."""
    if len(d) < 8 or struct.unpack_from("<I", d, 0)[0] != 0x10:
        return None
    flags = struct.unpack_from("<I", d, 4)[0]
    pmode = flags & 7
    off = 8
    clut = []
    if flags & 8:
        blen, _, _, cw, ch = struct.unpack_from("<I4H", d, off)
        clut = list(struct.unpack_from("<%dH" % (cw * ch), d, off + 12))
        off += blen
    blen, _, _, ww, h = struct.unpack_from("<I4H", d, off)
    px = d[off + 12:off + blen]
    if pmode == 0:
        w = ww * 4
        idx = [v for b in px for v in (b & 15, b >> 4)]
    elif pmode == 1:
        w = ww * 2
        idx = list(px)
    elif pmode == 2:
        w = ww
        idx = None
    else:
        return None
    out = bytearray()
    if idx is None:
        for i in range(w * h):
            out += bytes(vlz.to_rgb(struct.unpack_from("<H", px, i * 2)[0]))
    else:
        for i in idx[:w * h]:
            out += bytes(vlz.to_rgb(clut[i] if i < len(clut) else 0))
    return w, h, bytes(out)


def tim_scan(d):
    """Offsets of plausible embedded TIMs (4-aligned, sane block sizes and dimensions)."""
    out = []
    i = d.find(b"\x10\x00\x00\x00")
    while 0 <= i < len(d) - 20:
        if i % 4 == 0:
            flags = struct.unpack_from("<I", d, i + 4)[0]
            if flags in (0, 1, 2, 8, 9):
                try:
                    off = i + 8
                    if flags & 8:
                        blen, _, _, cw, ch = struct.unpack_from("<I4H", d, off)
                        if not (0 < cw <= 256 and 0 < ch <= 256 and blen == 12 + cw * ch * 2):
                            raise ValueError
                        off += blen
                    blen, _, _, ww, h = struct.unpack_from("<I4H", d, off)
                    if 0 < ww <= 1024 and 0 < h <= 512 and blen == 12 + ww * h * 2 and off + blen <= len(d):
                        out.append(i)
                except (ValueError, struct.error):
                    pass
        i = d.find(b"\x10\x00\x00\x00", i + 1)
    return out


def find_all(d, magic):
    i = d.find(magic)
    while i >= 0:
        yield i
        i = d.find(magic, i + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tree")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", help="comma list of extensions, e.g. CHM,VLY")
    a = ap.parse_args()
    from PIL import Image
    tree, out = Path(a.tree), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    only = {"." + e.strip(".").upper() for e in a.only.split(",")} if a.only else None
    dec = vlz.Decoder()
    rows, skipped = [], []
    for p in sorted(tree.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(tree).as_posix()
        ext = p.suffix.upper()
        if only and ext not in only:
            continue
        if ext in SKIP_EXT:
            skipped.append((rel, SKIP_EXT[ext]))
            continue
        d = p.read_bytes()
        stem = rel.replace("/", "_")
        found = 0
        if ext == ".LZD":
            d = lzd.decompress(d)[0]
        for o in tim_scan(d):
            t = tim_decode(d[o:])
            if t:
                w, h, rgb = t
                png = f"{stem}__{o:07x}.png"
                Image.frombytes("RGB", (w, h), rgb).save(out / png)
                rows.append((rel, o, "TIM" if ext != ".LZD" else "LZD/TIM", w, h, png))
                found += 1
        hits = [(o, "VLZ") for o, *_ in vlz.scan(d)] + [(o, "DVE") for m in (b"DVE ", b"DVEB") for o in find_all(d, m)]
        for o, kind in sorted(hits):
            try:
                if kind == "VLZ":
                    w, h, pix, clut = dec.decode(d[o:])
                else:
                    w, h, pix, clut = dec.decode_dve(d[o:])
            except Exception as e:  # noqa: BLE001 - report, never drop
                skipped.append((f"{rel}@{o:#x}", f"{kind} decode failed: {e}"))
                continue
            png = f"{stem}__{o:07x}.png"
            vlz.to_png(w, h, pix, clut, out / png)
            rows.append((rel, o, kind, w, h, png))
            found += 1
        if not found:
            skipped.append((rel, "no TIM/VLZ/DVE image found (format not decoded)"))
    with open(out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("file\toffset\tkind\tw\th\tpng\n")
        for r in rows:
            f.write("%s\t%#x\t%s\t%d\t%d\t%s\n" % r)
    with open(out / "skipped.tsv", "w", encoding="utf-8", newline="\n") as f:
        for r in skipped:
            f.write("%s\t%s\n" % r)
    by = {}
    for r in skipped:
        by.setdefault(r[1], []).append(r[0])
    print(f"{len(rows)} images -> {out}/index.tsv")
    for why, names in sorted(by.items()):
        ex = Path(names[0]).suffix
        print(f"skipped {len(names):4d}: {why} (e.g. {names[0]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
