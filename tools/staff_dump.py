"""Dump STAFF.CHM credit plates by table slot to PNGs (one sheet, zoomed), to read or check transcriptions.

    python -X utf8 tools/staff_dump.py SLOT.. [--disc 1] [--zoom 3] [--out work/gfx/staff_dump.png]

STAFF.CHM is a u32 offset table (443 slots, several may share a block) then DVE blocks (`gfx.staff_table`).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dve  # noqa: E402
import gfx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slots", nargs="+", type=int)
    ap.add_argument("--disc", type=int, default=1)
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--out", default="work/gfx/staff_dump.png")
    a = ap.parse_args()
    from PIL import Image
    data = (ROOT / f"work/disc{a.disc}/tree/STAFF.CHM").read_bytes()
    blocks = gfx.staff_blocks_of(data)
    tab = gfx.staff_table(data)
    ims = []
    for s in a.slots:
        w, h, m, clut, raw = dve.decode_raw(blocks[tab[s]])
        pix = raw if m else bytes(v for b in raw for v in (b & 15, b >> 4))
        tmp = ROOT / "work/gfx/_staff_tmp.png"
        gfx.to_rgb_png(w, h, pix, clut, tmp)
        ims.append(Image.open(tmp).convert("RGB"))
    W = max(i.width for i in ims)
    sheet = Image.new("RGB", (W, sum(i.height + 2 for i in ims)), (60, 0, 60))
    y = 0
    for i in ims:
        sheet.paste(i, (0, y))
        y += i.height + 2
    sheet = sheet.resize((sheet.width * a.zoom, sheet.height * a.zoom), Image.NEAREST)
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"{len(ims)} plates -> {out}")


if __name__ == "__main__":
    main()
