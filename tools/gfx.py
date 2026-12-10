"""Graphics text: English redraws of the disc's images, written back into their archives (docs/re/graphics.md §Redraws).

Groups (one TSV each under gfx/, one renderer each here):
  names   gfx/names.tsv  NAMEDATA.CHM dialogue name plates (96x32 4-bit DVE): idx, offset, jp, en ('/' = line break)
  cards   gfx/cards.tsv  EVCGDATA.CHM text over art (8-bit DVE/DVEB), one row per text piece (see cards_rows)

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


# Archives up to this size may be loaded whole (NAMEDATA, 43 KB: buffer unchecked), so they must not grow; bigger
# ones (EVCGDATA 22 MB, more than the PS1's RAM) can only be read entry by entry, so an appended block is fine.
WHOLE_MAX = 1 << 20


def chm_repack(data, replace):
    """Every block back to back in index order, `replace` swapped in (a small archive whose new blocks outgrow
    their slots). Shared blocks are written once and stay shared; empty entries point at the header's end."""
    ents = chm_entries(data)
    head = 8 * len(ents)
    out = bytearray(head)
    shared = {}
    for i, (o, s) in enumerate(ents):
        if i not in replace and (s == 0 or (o, s) in shared):
            struct.pack_into("<2I", out, 8 * i, *(shared[(o, s)] if s else (head, 0)))
            continue
        b = bytes(replace.get(i, data[o:o + s]))
        b += bytes(-len(b) % 4)
        struct.pack_into("<2I", out, 8 * i, len(out), len(b))
        if i not in replace:
            shared[(o, s)] = (len(out), len(b))
        out += b
    return bytes(out)


def chm_build(data, replace):
    """Archive with entries `replace` {index: block} swapped in, original layout kept: a new block goes into its
    entry's own slot when it fits (rest of the slot zeroed), else at the end of the file (4-aligned). Every other
    byte, the order (EVCGDATA's is not by index), shared blocks and gaps stay as they were."""
    ents = chm_entries(data)
    out = bytearray(data)
    if len(data) <= WHOLE_MAX and any(len(b) > ents[i][1] for i, b in replace.items()):
        packed = chm_repack(data, replace)
        if len(packed) <= len(data):
            return packed        # NAMEDATA: plates outgrow their slots one by one but the whole file shrinks
    for i, b in sorted(replace.items()):
        o, s = ents[i]
        shares = any(j != i and ents[j] == (o, s) for j in range(len(ents)))
        if len(b) <= s and not shares:
            out[o:o + s] = bytes(b) + bytes(s - len(b))
            struct.pack_into("<2I", out, 8 * i, o, len(b))
        else:
            out += bytes(-len(out) % 4)
            struct.pack_into("<2I", out, 8 * i, len(out), len(b))
            out += b
    return bytes(out)


# ---- lettering ----

class Lettering:
    """Antialiased coverage (PIL 'L', `im`) of text lines centred on each other, cropped to the ink. `cap_top` and
    `base` are the rows of the first line's cap height and the last line's baseline inside `im`: lay text out by
    them, not by the ink, so names with and without descenders sit on one baseline."""

    def __init__(self, lines, font, size, gap, just="c"):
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
            dr.text(((w - tw) // 2 + 1 if just == "c" else 1, y), t, font=f, fill=255)
            y += asc + desc + gap
        self.box = im.getbbox() or (0, 0, 1, 1)
        x0, y0, x1, y1 = self.box
        self.im = im.crop(self.box)
        self.cap_top = f.getbbox("H")[1] - y0
        self.base = asc + (len(lines) - 1) * (asc + desc + gap) - y0
        self.font, self.size = font, size


def fit(lines, max_w, max_h, sizes, fonts=(SANS_BOLD, NARROW_BOLD), gap=-2, just="c"):
    """First Lettering in order whose ink fits max_w x max_h; the regular font is tried before the narrow one at
    each size. just: c = lines centred on each other, l = left-justified."""
    for size in sizes:
        for font in fonts:
            t = Lettering(lines, font, size, gap, just)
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


# ---- group: cards (EVCGDATA.CHM text over art: location/date cards) ----
#
# gfx/cards.tsv, one row per text piece: idx, jp, en ('/' = line break), erase x,y,w,h (the Japanese inside it is
# masked and inpainted), box x,y,w,h (the English is fitted and placed in it), align l/c/r, size (largest point
# size tried; smaller ones follow down to 10), style (the card's own: w = white ink, dark rim; k = black ink,
# white rim; t = a text card: the erase rect is cleared to the card's background colour, the ink is the card's
# brightest grey, no rim, lines 2 px tighter; the block is centred in the box and align l left-justifies its
# lines; d = dark ink straight on paper: the dark pixels are inpainted, the ink is the darkest colour there;
# p = paste: no text, the original pixels of the erase rect are copied to box x,y after everything else, e.g. to
# move a coloured digit the font can't draw; b = bright plate: the erase rect is cleared to its own commonest
# colour and lettered in the brightest colour of the Japanese ink, no rim; r = bright coloured brush ink on dark
# art: the saturated bright pixels (not blue ones) are inpainted, the ink is their commonest colour, no rim; o = w
# whose thick black outline is erased too; i = in-game menu text in a screenshot: every bright pixel is inpainted,
# the ink is the commonest bright colour (white, the yellow cursor word, grey), no rim; x = pale ink, not red or
# orange, with its dark outline, over a flame: the ink is its commonest colour, dark rim; n = black ink on a wooden
# plate: only near-black pixels are inpainted (the wood is dark too), the ink is the darkest colour there, no rim;
# v = n set along the box's height and turned to read top to bottom, for the vertical plates of the omake menu;
# c = coloured ink on wood (blue, green or deep red, told from the orange wood by hue): the ink is its commonest
# colour, no rim, e.g. the coloured 一二三 marks of 239).

CARDS = GFX / "cards.tsv"
WHITE, DARK = (248, 248, 248), (16, 8, 8)
CARD_STYLE = {"w": (WHITE, DARK), "k": (DARK, WHITE), "o": (WHITE, DARK), "x": (None, DARK)}   # (ink, rim)


def cards_rows():
    rows = [l.rstrip("\n").split("\t") for l in CARDS.open(encoding="utf-8")][1:]
    out = {}
    for r in rows:
        assert len(r) == 8, r
        rect = lambda s: tuple(int(v) for v in s.split(","))  # noqa: E731
        out.setdefault(int(r[0]), []).append(
            dict(jp=r[1], en=r[2], erase=rect(r[3]), box=rect(r[4]), align=r[5], size=int(r[6]), style=r[7]))
    return out


def text_mask(rgb, rect, style="w", grow=2):
    """Pixels of the lettering inside rect: bright unsaturated ones (white ink, or the white rim of black ink, whose
    near-black core joins them), grown by `grow` to take the rim and the antialias."""
    import numpy as np
    x, y, w, h = rect
    sub = rgb[y:y + h, x:x + w].astype(int)
    lum = sub.max(axis=2)
    sat = sub.max(axis=2) - sub.min(axis=2)
    core = (lum >= 100) & (sat < 48)        # 168 left a dim antialias pixel of 年 on card 0
    if style == "d":                        # dark ink straight on paper
        core, grow = lum < 120, 1
    if style == "r":                        # bright coloured ink (red/green brush) on dark art, never blue
        core = (lum >= 150) & (sat >= 100) & (sub[..., 2] < sub[..., :2].max(axis=2))
        near = core.copy()                  # its black outline, if any: dark pixels within 3 px
        for _ in range(3):
            g = near.copy()
            g[1:] |= near[:-1]
            g[:-1] |= near[1:]
            g[:, 1:] |= near[:, :-1]
            g[:, :-1] |= near[:, 1:]
            near = g
        core |= near & (lum < 36)
    if style == "i":                        # any bright ink (white, yellow, grey menu text) on a dark textured panel
        core, grow = lum >= 100, 1
    if style == "x":                        # pale (green/grey) ink with a dark outline over a warm flame
        core = (lum >= 100) & (sub[..., 1] >= sub[..., 0] - 10)
        near = core.copy()
        for _ in range(2):
            g = near.copy()
            g[1:] |= near[:-1]
            g[:-1] |= near[1:]
            g[:, 1:] |= near[:, :-1]
            g[:, :-1] |= near[:, 1:]
            near = g
        core, grow = core | (near & (lum < 48)), 1
    if style == "o":                        # white ink with a thick black outline on dark art
        core, grow = core | (lum < 36), 1
    if style == "c":                        # coloured ink on wood, told from the orange wood by hue (sat overlaps)
        r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
        core, grow = (b > r) | (g > r) | (r - g >= 90), 2   # 1 left a blue/green speck by the 1 and 2
    if style in ("n", "v"):                 # black ink on a wooden plate (the wood itself is lum 48-120); grow 2:
        core, grow = lum < 40, 2            # with 1 the grey antialias of 夏 stayed as a ghost stroke (card 649)
    if style == "k":
        core |= lum < 56
    m = np.zeros(rgb.shape[:2], bool)
    m[y:y + h, x:x + w] = core
    for _ in range(grow):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        m = g
    return m


def inpaint(rgb, mask):
    """Onion-peel fill: each masked pixel, from the edge in, takes the mean of its known 8-neighbours."""
    import numpy as np
    img = rgb.astype(float)
    known = ~mask
    h, w = known.shape
    while not known.all():
        acc = np.zeros_like(img)
        cnt = np.zeros((h, w))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                ys = slice(max(0, dy), h + min(0, dy))
                yd = slice(max(0, -dy), h + min(0, -dy))
                xs = slice(max(0, dx), w + min(0, dx))
                xd = slice(max(0, -dx), w + min(0, -dx))
                k = known[ys, xs]
                acc[yd, xd] += img[ys, xs] * k[..., None]
                cnt[yd, xd] += k
        front = ~known & (cnt > 0)
        if not front.any():
            break
        img[front] = acc[front] / cnt[front][:, None]
        known = known | front
    return img


def quantize(img, clut, used=None):
    """RGB float image -> CLUT indices (nearest colour). A CLUT word 0 is transparent on the PS1: used only for
    exact black."""
    import numpy as np
    pal = np.array([_rgb(c) for c in clut], float)
    pal[[i for i, c in enumerate(clut) if c == 0]] = 1e6
    if used is not None:          # only colours the original image uses (unused CLUT slots can be anything)
        pal[[i for i in range(len(clut)) if i not in used]] = 1e6
    flat = img.reshape(-1, 3)
    out = np.empty(len(flat), np.uint8)
    for s in range(0, len(flat), 4096):
        d = ((flat[s:s + 4096, None, :] - pal[None]) ** 2).sum(axis=2)
        out[s:s + 4096] = d.argmin(axis=1)
    zero = [i for i, c in enumerate(clut) if c == 0]
    if zero:
        out[(flat == 0).all(axis=1)] = zero[0]
    return out.reshape(img.shape[:2])


def letter_card(img, piece, ink=None):
    """Draw piece['en'] into piece['box'] on the float RGB image, antialiased, with a 1 px rim (CARD_STYLE; style t:
    `ink`, no rim)."""
    import numpy as np
    bx, by, bw, bh = piece["box"]
    just = "l" if piece["align"] == "l" and piece["style"] == "t" else "c"
    vert = piece["style"] == "v"              # set along the box's height, turned to read top to bottom
    fw, fh = (bh, bw) if vert else (bw, bh)
    t = fit(piece["en"].split("/"), fw - 2, fh - 2, range(piece["size"], 9, -1),
            gap=-2 if piece["style"] == "t" else 0, just=just)
    cov = np.asarray(t.im, float) / 255
    if vert:
        cov = np.rot90(cov, -1)
    th, tw = cov.shape
    x0 = {"l": bx + 1, "c": bx + (bw - tw) // 2, "r": bx + bw - 1 - tw}[piece["align"]]
    y0 = by + (bh - th) // 2
    if piece["style"] == "t":                 # the block centred; align chose the lines' justification
        x0 = bx + (bw - tw) // 2
    if piece["style"] in ("t", "d", "b", "r", "i", "n", "v", "c"):  # no rim: `ink` straight on the ground
        reg = img[y0:y0 + th, x0:x0 + tw]
        a = cov[..., None]
        reg[:] = reg * (1 - a) + np.array(ink) * a
        return img
    ink_c, rim_c = CARD_STYLE[piece["style"]]
    ink = ink_c or ink                        # None: the colour found in the Japanese
    rim = np.zeros((th + 2, tw + 2))
    for dy in range(3):
        for dx in range(3):
            rim[dy:dy + th, dx:dx + tw] = np.maximum(rim[dy:dy + th, dx:dx + tw], cov)
    reg = img[y0 - 1:y0 + th + 1, x0 - 1:x0 + tw + 1]
    a = np.clip(rim * 1.4, 0, 1)[..., None]
    reg[:] = reg * (1 - a) + np.array(rim_c) * a
    reg = img[y0:y0 + th, x0:x0 + tw]
    a = cov[..., None]
    reg[:] = reg * (1 - a) + np.array(ink) * a
    return img


def render_card_image(blob, pieces):
    """(w, h, mode, clut, 8-bit indices) of the card with every piece erased and lettered."""
    import numpy as np
    w, h, mode, clut, raw = dve.decode_raw(blob)
    assert mode, "cards are 8-bit"
    idx = np.frombuffer(raw, np.uint8).reshape(h, w)
    pal = np.array([_rgb(c) for c in clut], np.uint8)
    rgb = pal[idx]
    used = set(np.unique(idx).tolist())
    mask = np.zeros((h, w), bool)
    clear = np.zeros((h, w), bool)
    pastes = [p for p in pieces if p["style"] == "p"]
    pieces = [p for p in pieces if p["style"] != "p"]
    for p in pieces:
        if p["style"] in ("t", "b"):
            x, y, ww, hh = p["erase"]
            clear[y:y + hh, x:x + ww] = True
        else:
            mask |= text_mask(rgb, p["erase"], p["style"])
    img = inpaint(rgb, mask)
    ink = None
    bgs = []                                  # (rect, background index) of each cleared rect
    for p in pieces:
        if p["style"] not in ("t", "b"):
            continue
        x, y, ww, hh = p["erase"]
        vals, cnt = np.unique(idx[y:y + hh, x:x + ww], return_counts=True)
        bg = vals[cnt.argmax()]               # the rect's own ground (b plates sit on art)
        img[y:y + hh, x:x + ww] = pal[bg]
        bgs.append((p["erase"], bg))
    if clear.any():
        sub = rgb[clear].astype(int)
        grey = sub[(sub.max(axis=1) - sub.min(axis=1)) < 32]
        ink = tuple(grey[grey.sum(axis=1).argmax()])
        mask |= clear
    for p in pieces:
        x, y, ww, hh = p["erase"]
        sub = rgb[y:y + hh, x:x + ww].reshape(-1, 3).astype(int)
        pink = ink
        if p["style"] in ("d", "n", "v"):     # the darkest colour of the Japanese ink
            pink = tuple(sub[sub.sum(axis=1).argmin()])
        if p["style"] == "b":                 # the brightest colour of the Japanese ink (coloured plates)
            pink = tuple(sub[sub.sum(axis=1).argmax()])
        if p["style"] == "r":                 # the commonest colour of the coloured ink
            core = sub[(sub.max(axis=1) >= 150) & (sub.max(axis=1) - sub.min(axis=1) >= 100)
                       & (sub[:, 2] < sub[:, :2].max(axis=1))]
            vals, cnt = np.unique(core, axis=0, return_counts=True)
            pink = tuple(vals[cnt.argmax()])
        if p["style"] == "c":                 # the commonest colour of the coloured ink (same hue test as text_mask)
            r, g, b = sub[:, 0], sub[:, 1], sub[:, 2]
            vals, cnt = np.unique(sub[(b > r) | (g > r) | (r - g >= 90)], axis=0, return_counts=True)
            pink = tuple(vals[cnt.argmax()])
        if p["style"] in ("i", "x"):          # the commonest bright colour (the text's own: white, yellow, grey)
            keep = sub.max(axis=1) >= 100
            if p["style"] == "x":
                keep &= sub[:, 1] >= sub[:, 0] - 10
            vals, cnt = np.unique(sub[keep], axis=0, return_counts=True)
            pink = tuple(vals[cnt.argmax()])
        img = letter_card(img, p, pink)
    new = quantize(img, clut, used)
    for (x, y, ww, hh), bg in bgs:
        reg = new[y:y + hh, x:x + ww]
        reg[(img[y:y + hh, x:x + ww] == pal[bg]).all(axis=2)] = bg
    # pixels nothing touched keep their original index (quantize could pick a twin colour)
    touched = mask.copy()
    for p in pieces:
        bx, by, bw, bh = p["box"]
        touched[max(0, by - 1):by + bh + 1, max(0, bx - 1):bx + bw + 1] = True
    new[~touched] = idx[~touched]
    for p in pastes:                          # original pixels moved, indices exact
        sx, sy, sw, sh = p["erase"]
        dx, dy = p["box"][:2]
        new[dy:dy + sh, dx:dx + sw] = idx[sy:sy + sh, sx:sx + sw]
    return w, h, mode, clut, new


def dveb(w, h, mode, clut, raw, tail):
    """Uncompressed 8-bit block (the decoder copies it when header byte 3 is not ' '): header, big-endian CLUT,
    pixels. Noisy art can compress worse than this."""
    assert mode and len(raw) == w * h
    return b"DVEB" + struct.pack("<4H", w, h, mode, len(clut)) + tail + struct.pack(">%dH" % len(clut), *clut) + raw


def cards_blocks(chm):
    ents = chm_entries(chm)
    out = {}
    for i, pieces in cards_rows().items():
        o, s = ents[i]
        blob = chm[o:o + s]
        w, h, mode, clut, pix = render_card_image(blob, pieces)
        a = dve.encode(w, h, mode, clut, pix.tobytes(), blob[12:16])
        b = dveb(w, h, mode, clut, pix.tobytes(), blob[12:16])
        out[i] = min(a, b, key=len)
    return out


GROUPS = {"names": ("NAMEDATA.CHM", names_blocks, NAMES),
          "cards": ("EVCGDATA.CHM", cards_blocks, CARDS)}


# ---- group: loading (two TIMs inside the EXE, same offsets on all three discs) ----

LOAD_CARD = 0x41140      # 64x96 8-bit: 読み込み中… down a red disc (scene loads)
LOAD_BANNER = 0x42C18    # 136x16 4-bit: ◆読み込み中◆, per-glyph sheen (index 1 bright orange .. 15 dark red)
LOADING = "Loading"


def tim_parts(data, off):
    """(bpp, width px, height, clut list, pixel data offset, pixel byte count) of the TIM at `off`."""
    flags = struct.unpack_from("<I", data, off + 4)[0]
    p = off + 8
    clut = []
    if flags & 8:
        blen, _x, _y, cw, ch = struct.unpack_from("<I4H", data, p)
        clut = list(struct.unpack_from("<%dH" % (cw * ch), data, p + 12))
        p += blen
    blen, _x, _y, w16, h = struct.unpack_from("<I4H", data, p)
    bpp = {0: 4, 1: 8, 2: 16}[flags & 7]
    return bpp, w16 * 16 // bpp, h, clut, p + 12, blen - 12


def _rgb(c):
    return ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3)


def render_banner(data):
    bpp, w, h, clut, p, n = tim_parts(data, LOAD_BANNER)
    assert (bpp, w, h) == (4, 136, 16)
    pix = [v for b in data[p:p + n] for v in (b & 15, b >> 4)]
    for y in range(h):                      # clear between the diamonds (x 8..22 and 113..127 keep theirs)
        for x in range(23, 113):
            pix[y * w + x] = 0
    from PIL import ImageFont
    t = fit([LOADING], 84, 15, (16, 15, 14), (SANS_BOLD,), gap=0)
    f = ImageFont.truetype(str(t.font), t.size)
    x0 = 23 + (90 - t.im.width) // 2
    y0 = (BAND_H - (t.base - t.cap_top)) // 2 - t.cap_top
    y0 = max(0, min(y0, h - t.im.height))
    # letter boxes along the word, for the per-glyph sheen
    edges, acc = [], t.box[0]
    for ch in LOADING:
        adv = f.getlength(ch)
        edges.append((acc - t.box[0], acc + adv - t.box[0]))
        acc += adv
    c = t.im.load()
    for y in range(t.im.height):
        for x in range(t.im.width):
            if c[x, y] < 110:
                continue
            lx0, lx1 = next(((a, b) for a, b in edges if a <= x + 1 < b + 1), edges[-1])
            u = (x - lx0) / max(1, lx1 - lx0)          # 0 left .. 1 right
            v = y / max(1, t.im.height - 1)            # 0 top .. 1 bottom
            s = (u + (1 - v)) / 2                      # 0 bottom-left (bright) .. 1 top-right (dark)
            pix[(y0 + y) * w + x0 + x] = 1 + min(14, int(s * 15))
    return {p: bytes(pix[i] | pix[i + 1] << 4 for i in range(0, len(pix), 2))}


def render_card(data):
    """Inpaint the vertical text off the red disc (each covered pixel takes the commonest colour at its radius
    from the uncovered ring), then letter LOADING across the disc in the text's own greys."""
    import math
    bpp, w, h, clut, p, n = tim_parts(data, LOAD_CARD)
    assert (bpp, w, h) == (8, 64, 96)
    pix = list(data[p:p + n])
    rgb = [_rgb(c) for c in clut]
    grey = lambda i: max(rgb[i]) - min(rgb[i]) < 40 and max(rgb[i]) >= 64  # noqa: E731 - text greys
    # the whole text column (grey pixels' x range + 2): its reddish antialias rims are not grey
    xs = [x for y in range(h) for x in range(w) if grey(pix[y * w + x])]
    cx0, cx1 = min(xs) - 2, max(xs) + 2
    text = {(x, y) for y in range(h) for x in range(cx0, cx1 + 1)}
    reds = [(x, y) for y in range(h) for x in range(w) if (x, y) not in text and rgb[pix[y * w + x]][0] > 60]
    cx = (min(x for x, _ in reds) + max(x for x, _ in reds)) / 2 - 0.5
    cy = (min(y for _, y in reds) + max(y for _, y in reds)) / 2
    by_r = {}
    for x, y in ((x, y) for y in range(h) for x in range(w) if (x, y) not in text):
        by_r.setdefault(round(2 * math.hypot(x - cx, y - cy)), []).append(pix[y * w + x])
    for x, y in text:
        r = round(2 * math.hypot(x - cx, y - cy))
        ring = by_r[min(by_r, key=lambda k: abs(k - r))]   # nearest sampled radius (the centre has none)
        pix[y * w + x] = max(set(ring), key=ring.count)
    # ink: the brightest text grey; antialias: a mid grey; both from the original's text pixels
    greys = sorted({i for i in range(len(rgb)) if grey(i)}, key=lambda i: -sum(rgb[i]))
    ink, mid = greys[0], greys[len(greys) // 2]
    t = fit([LOADING], 44, 16, (13, 12), (NARROW_BOLD,), gap=0)
    x0 = round(cx + 0.5 - t.im.width / 2)
    y0 = round(cy) - (t.base - t.cap_top) // 2 - t.cap_top
    c = t.im.load()
    for y in range(t.im.height):
        for x in range(t.im.width):
            v = c[x, y]
            if v >= 150:
                pix[(y0 + y) * w + x0 + x] = ink
            elif v >= 70:
                pix[(y0 + y) * w + x0 + x] = mid
    return {p: bytes(pix)}


def loading_patch(exe):
    """{file offset: new pixel bytes} for both loading images (same length as the original pixels)."""
    out = {}
    out.update(render_banner(exe))
    out.update(render_card(exe))
    return out


def loading_spans(exe):
    spans = []
    for off in (LOAD_CARD, LOAD_BANNER):
        *_, p, n = tim_parts(exe, off)
        spans.append((p, p + n))
    return spans


# ---- build hooks ----

def exe_name(tree):
    return next(p.name for p in tree.glob("SLPS_*"))


def patches(disc, tree, prior=None):
    """{disc path: bytes} for every group whose TSV exists (all discs carry the same image archives), plus the
    loading images in the EXE, written over `prior`'s copy of the EXE when the text build already patched it."""
    prior = prior or {}
    out, repl = {}, {}
    for name, (rel, make, tsv) in GROUPS.items():
        if not tsv.exists() or not (tree / rel).exists():
            continue
        new = make((tree / rel).read_bytes())
        clash = set(repl.get(rel, {})) & set(new)
        assert not clash, f"{name}: {rel} entries {sorted(clash)} already replaced by another group"
        repl.setdefault(rel, {}).update(new)
    for rel, r in repl.items():
        out[rel] = chm_build((tree / rel).read_bytes(), r)
    rel = exe_name(tree)
    exe = bytearray(prior.get(rel) or (tree / rel).read_bytes())
    for off, b in loading_patch((tree / rel).read_bytes()).items():
        exe[off:off + len(b)] = b
    out[rel] = bytes(exe)
    return out


def verify(rel, orig, new):
    """Problems with a rebuilt archive: entry count, untouched entries byte for byte, replaced entries decode to the
    original's size, mode and CLUT, and the file does not grow (the loader's buffer is unchecked)."""
    errs = []
    a, b = chm_entries(orig), chm_entries(new)
    if len(a) != len(b):
        return [f"{rel}: {len(b)} entries, original {len(a)}"]
    if len(new) > len(orig) and len(orig) <= WHOLE_MAX:
        errs.append(f"{rel}: grew from {len(orig)} to {len(new)} bytes")
    for i, ((oa, sa), (ob, sb)) in enumerate(zip(a, b)):
        x, y = orig[oa:oa + sa], new[ob:ob + sb]
        if x == y:
            continue
        if x[:4] not in (b"DVE ", b"DVEB") or y[:4] not in (b"DVE ", b"DVEB"):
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
        if rel.endswith(".CHM"):     # the EXE's loading pixels are span-checked by build.verify_bins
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
