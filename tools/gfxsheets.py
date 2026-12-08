"""Labelled contact sheets from a gfxsweep index, for the graphics-text review.

    python -X utf8 tools/gfxsheets.py work/gfx/sweep1 [--per 20] [--width 1600] [--group FACEDATA.CHM]
Each cell is labelled with its row number in index.tsv (1-based, header excluded). Writes SWEEP/sheets/<group>_NN.png
and SWEEP/sheets/sheets.tsv (sheet, first row, last row). Groups = top-level file or folder of the path.
"""
import argparse
import sys
from pathlib import Path


def main():
    from PIL import Image, ImageDraw
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep")
    ap.add_argument("--per", type=int, default=20)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--group", action="append")
    a = ap.parse_args()
    sw = Path(a.sweep)
    rows = [l.rstrip("\n").split("\t") for l in (sw / "index.tsv").open(encoding="utf-8")][1:]
    groups = {}
    for n, r in enumerate(rows, 1):
        g = r[0].split("/")[0]
        if a.group and g not in a.group:
            continue
        groups.setdefault(g, []).append((n, r))
    outd = sw / "sheets"
    outd.mkdir(exist_ok=True)
    listing = []
    for g, items in groups.items():
        for p in range(0, len(items), a.per):
            chunk = items[p:p + a.per]
            ims = [(n, Image.open(sw / r[5]).convert("RGB")) for n, r in chunk]
            cols = 4 if max(im.width for _, im in ims) > 200 else 6
            cw = a.width // cols
            cells = []
            for n, im in ims:
                s = min(cw / im.width, 1.0 if im.width > 200 else 2.0)
                im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)
                cells.append((n, im))
            rh = []
            for i in range(0, len(cells), cols):
                rh.append(max(im.height for _, im in cells[i:i + cols]) + 14)
            page = Image.new("RGB", (a.width, sum(rh)), (40, 0, 60))
            dr = ImageDraw.Draw(page)
            y = 0
            for ri, i in enumerate(range(0, len(cells), cols)):
                for ci, (n, im) in enumerate(cells[i:i + cols]):
                    x = ci * cw
                    dr.text((x + 2, y), f"#{n}", fill=(255, 255, 0))
                    page.paste(im, (x, y + 14))
                y += rh[ri]
            name = f"{g.replace('.', '_')}_{p // a.per + 1:02d}.png"
            page.save(outd / name)
            listing.append((name, chunk[0][0], chunk[-1][0]))
    with (outd / "sheets.tsv").open("w", encoding="utf-8", newline="\n") as f:
        for r in listing:
            f.write("%s\t%d\t%d\n" % r)
    print(f"{len(listing)} sheets -> {outd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
