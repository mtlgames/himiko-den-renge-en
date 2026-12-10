"""Graphics text: English redraws of the disc's images, written back into their archives (docs/re/graphics.md §Redraws).

Groups (one TSV each under gfx/, one renderer each here):
  names   gfx/names.tsv  NAMEDATA.CHM dialogue name plates (96x32 4-bit DVE): idx, offset, jp, en ('/' = line break)

    python -X utf8 tools/gfx.py preview [GROUP]   -> work/gfx/out/<group>/NN.png + compare.png (original | English)
    python -X utf8 tools/gfx.py check             render every group, rebuild its archive, verify (no disc writes)
The build calls patches(disc, tree) and verify(rel, orig, new).
"""
import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dve  # noqa: E402

FONTS = ROOT / "fonts"
GFX = ROOT / "gfx"
OUT = ROOT / "work/gfx/out"
SANS_BOLD = FONTS / "PT_Sans-Web-Bold.ttf"
NARROW_BOLD = FONTS / "PT_Sans-Narrow-Web-Bold.ttf"


# ---- CHM archives: u32 (offset, size) pairs, then the blocks back to back ----

def chm_entries(data):
    first = struct.unpack_from("<I", data, 0)[0]
    return [struct.unpack_from("<2I", data, 8 * i) for i in range(first // 8)]


def chm_build(data, replace):
    """Archive with entries `replace` {index: block} swapped in; every other block kept byte for byte, in order."""
    ents = chm_entries(data)
    head = 8 * len(ents)
    blocks = [replace.get(i, data[o:o + s]) for i, (o, s) in enumerate(ents)]
    out = bytearray(head)
    for i, b in enumerate(blocks):
        b = bytes(b) + bytes(-len(b) % 4)
        struct.pack_into("<2I", out, 8 * i, len(out), len(b))
        out += b
    return bytes(out)


# ---- lettering ----

class Lettering:
    """Antialiased coverage (PIL 'L', `im`) of text lines centred on each other, cropped to the ink. `cap_top` and
    `base` are the rows of the first line's cap height and the last line's baseline inside `im`: lay text out by
    them, not by the ink, so names with and without descenders sit on one baseline."""

    def __init__(self, lines, font, size, gap):
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(str(font), size)
        asc, desc = f.getmetrics()
        widths = [int(f.getlength(t)) + 2 for t in lines]
        w = max(widths) + 4
        h = (asc + desc) * len(lines) + gap * (len(lines) - 1)
        im = Image.new("L", (w, h), 0)
        dr = ImageDraw.Draw(im)
        y = 0
        for t, tw in zip(lines, widths):
            dr.text(((w - tw) // 2 + 1, y), t, font=f, fill=255)
            y += asc + desc + gap
        self.box = im.getbbox() or (0, 0, 1, 1)
        x0, y0, x1, y1 = self.box
        self.im = im.crop(self.box)
        self.cap_top = f.getbbox("H")[1] - y0
        self.base = asc + (len(lines) - 1) * (asc + desc + gap) - y0
        self.font, self.size = font, size


def fit(lines, max_w, max_h, sizes, fonts=(SANS_BOLD, NARROW_BOLD), gap=-2):
    """First Lettering in order whose ink fits max_w x max_h; the regular font is tried before the narrow one at
    each size."""
    for size in sizes:
        for font in fonts:
            t = Lettering(lines, font, size, gap)
            if t.im.width <= max_w and t.im.height <= max_h:
                return t
    raise ValueError("does not fit: %r" % (lines,))


def ink_map(cov, levels):
    """Coverage 0..255 -> palette index by thresholds [(min coverage, index)], highest first; None = no ink."""
    for t, idx in levels:
        if cov >= t:
            return idx
    return None


# ---- group: names (NAMEDATA.CHM) ----

NAMES = GFX / "names.tsv"
PLATE_W, PLATE_H, PLATE_BG = 96, 32, 15
# The dialogue box shows only the top band (rows 0-15, the kanji row) over its red bar, whose end caps cover
# about 6 px each side (a_00_0 f9900 on the original: 日魅子 at x 25-70, rows 2-13). The bottom band (kana reading)
# gets the same name in its gold, in case another screen shows it.
BAND_H = 16
BAND_X = 5                     # ink stays inside x 5..90
NAME_FONT, NAME_SIZE = NARROW_BOLD, 14   # one font and size for every plate
# band colours: ink, two antialias steps; 14 = the drop shadow (+1,+1)
NAME_LEVELS = [(150, 0), (90, 2), (40, 5)]
READING_LEVELS = [(150, 1), (90, 3), (40, 6)]
NAME_SHADOW = 14


def names_rows():
    rows = [l.rstrip("\n").split("\t") for l in NAMES.open(encoding="utf-8")][1:]
    for r in rows:
        assert len(r) == 4, r
    return [(int(r[0]), r[2], r[3]) for r in rows if r[3]]


def plate_lettering(en):
    """One line inside a 16-row band: cap top to descender bottom within rows 1..14, width within the bar."""
    return fit([en], PLATE_W - 2 * BAND_X, BAND_H - 2, (NAME_SIZE,), (NAME_FONT,))


def render_plate(en):
    """96x32 4-bit plate (pixel indices, row-major): `en` in the top band (grey) and the bottom band (gold)."""
    t = plate_lettering(en)
    cov = t.im
    pix = [PLATE_BG] * (PLATE_W * PLATE_H)
    x0 = (PLATE_W - cov.width) // 2
    # centre cap top..baseline in the band; descenders hang below, held inside the band
    y0 = (BAND_H - (t.base - t.cap_top)) // 2 - t.cap_top
    y0 = max(1, min(y0, BAND_H - 1 - cov.height))
    c = cov.load()
    for band, levels in ((0, NAME_LEVELS), (BAND_H, READING_LEVELS)):
        ink = set()
        for y in range(cov.height):
            for x in range(cov.width):
                idx = ink_map(c[x, y], levels)
                if idx is not None:
                    pix[(band + y0 + y) * PLATE_W + x0 + x] = idx
                    ink.add((x0 + x, band + y0 + y))
        for (x, y) in sorted(ink):
            sx, sy = x + 1, y + 1
            if sx < PLATE_W and sy < band + BAND_H and (sx, sy) not in ink:
                pix[sy * PLATE_W + sx] = NAME_SHADOW
    return pix


def pack4(pix):
    return bytes(pix[i] | pix[i + 1] << 4 for i in range(0, len(pix), 2))


def names_blocks(chm):
    """{entry index: new DVE block} for NAMEDATA.CHM."""
    ents = chm_entries(chm)
    out = {}
    for idx, _jp, en in names_rows():
        o, s = ents[idx]
        blob = chm[o:o + s]
        w, h, mode, ncol = struct.unpack_from("<4H", blob, 4)
        assert (w, h, mode, ncol) == (PLATE_W, PLATE_H, 0, 16), (idx, w, h, mode, ncol)
        clut = list(struct.unpack_from(">16H", blob, 16))
        out[idx] = dve.encode(w, h, mode, clut, pack4(render_plate(en)), blob[12:16])
    return out


GROUPS = {"names": ("NAMEDATA.CHM", names_blocks, NAMES)}


# ---- build hooks ----

def patches(disc, tree):
    """{disc path: bytes} for every group whose TSV exists (all discs carry the same image archives)."""
    out = {}
    for name, (rel, make, tsv) in GROUPS.items():
        if not tsv.exists() or not (tree / rel).exists():
            continue
        orig = (tree / rel).read_bytes()
        out[rel] = chm_build(orig, make(orig))
    return out


def verify(rel, orig, new):
    """Problems with a rebuilt archive: entry count, untouched entries byte for byte, replaced entries decode to the
    original's size, mode and CLUT, and the file does not grow (the loader's buffer is unchecked)."""
    errs = []
    a, b = chm_entries(orig), chm_entries(new)
    if len(a) != len(b):
        return [f"{rel}: {len(b)} entries, original {len(a)}"]
    if len(new) > len(orig):
        errs.append(f"{rel}: grew from {len(orig)} to {len(new)} bytes")
    for i, ((oa, sa), (ob, sb)) in enumerate(zip(a, b)):
        x, y = orig[oa:oa + sa], new[ob:ob + sb]
        if x == y:
            continue
        if x[:4] != b"DVE " or y[:4] != b"DVE ":
            errs.append(f"{rel} #{i}: changed, not a DVE block")
            continue
        try:
            w, h, m, clut, _ = dve.decode_raw(x)
            w2, h2, m2, clut2, _ = dve.decode_raw(y)
        except Exception as e:  # noqa: BLE001 - any decoder fault is a broken block
            errs.append(f"{rel} #{i}: does not decode ({e})")
            continue
        if (w, h, m, clut) != (w2, h2, m2, clut2):
            errs.append(f"{rel} #{i}: size/mode/CLUT changed")
    return errs


# ---- preview / check ----

def to_rgb_png(w, h, pix, clut, path):
    import vlz
    vlz.to_png(w, h, bytes(pix), clut + [0] * (256 - len(clut)), path)


def preview(groups):
    from PIL import Image
    tree = ROOT / "work/disc1/tree"
    for name in groups:
        rel, make, _ = GROUPS[name]
        orig = (tree / rel).read_bytes()
        new = chm_build(orig, make(orig))
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        pairs = []
        for i, ((oa, sa), (ob, sb)) in enumerate(zip(chm_entries(orig), chm_entries(new))):
            if orig[oa:oa + sa] == new[ob:ob + sb]:
                continue
            for tag, blob in (("jp", orig[oa:oa + sa]), ("en", new[ob:ob + sb])):
                w, h, m, clut, raw = dve.decode_raw(blob)
                pix = raw if m else bytes(v for b in raw for v in (b & 15, b >> 4))
                to_rgb_png(w, h, pix, clut, d / f"{i:03d}_{tag}.png")
            pairs.append(i)
        # one compare sheet: original | English per row, 3x
        ims = [(Image.open(d / f"{i:03d}_jp.png"), Image.open(d / f"{i:03d}_en.png")) for i in pairs]
        if ims:
            w, h = ims[0][0].size
            cols = 2
            per_col = -(-len(ims) // cols)
            sheet = Image.new("RGB", (cols * (2 * w + 8), per_col * (h + 2)), (60, 0, 60))
            for k, (a, b) in enumerate(ims):
                x, y = (k // per_col) * (2 * w + 8), (k % per_col) * (h + 2)
                sheet.paste(a, (x, y))
                sheet.paste(b, (x + w, y))
            sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
            sheet.save(d / "compare.png")
        print(f"{name}: {len(pairs)} images -> {d}  ({len(orig)} -> {len(new)} bytes)")


def check():
    tree = ROOT / "work/disc1/tree"
    errs = []
    for rel, new in patches(1, tree).items():
        errs += verify(rel, (tree / rel).read_bytes(), new)
    for e in errs:
        print(e)
    print("gfx check: %d problems" % len(errs))
    return 1 if errs else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("preview", "check"))
    ap.add_argument("groups", nargs="*")
    a = ap.parse_args()
    if a.cmd == "preview":
        preview(a.groups or list(GROUPS))
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())
