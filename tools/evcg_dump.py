"""Dump EVCGDATA.CHM entries (original disc-1 tree) as PNGs: python -X utf8 tools/evcg_dump.py IDX.. [--out DIR]
[--zoom N]. Prints each entry's size, mode and CLUT length. Used to plan the cards group (gfx/cards.tsv)."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import dve  # noqa: E402
import gfx  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idx", nargs="+", type=int)
    ap.add_argument("--out", default=str(ROOT / "work/gfx/evcg"))
    ap.add_argument("--disc", type=int, default=1)
    ap.add_argument("--zoom", type=int, default=1)
    a = ap.parse_args()
    from PIL import Image
    chm = (ROOT / f"work/disc{a.disc}/tree/EVCGDATA.CHM").read_bytes()
    ents = gfx.chm_entries(chm)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i in a.idx:
        o, s = ents[i]
        blob = chm[o:o + s]
        w, h, m, clut, raw = dve.decode_raw(blob)
        pix = raw if m else bytes(v for b in raw for v in (b & 15, b >> 4))
        p = out / f"{i:03d}.png"
        gfx.to_rgb_png(w, h, pix, clut, p)
        if a.zoom > 1:
            im = Image.open(p)
            im.resize((w * a.zoom, h * a.zoom), Image.NEAREST).save(p)
        print(f"{i}: {blob[:4]!r} {w}x{h} mode {m} clut {len(clut)} size {s} -> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
