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


def wrap_words(paras, font, size, max_w):
    """Greedy word wrap of each paragraph to max_w pixels at this font and size; an empty paragraph stays a blank
    line (paragraph spacing)."""
    from PIL import ImageFont
    f = ImageFont.truetype(str(font), size)
    out = []
    for p in paras:
        line = ""
        for word in p.split():
            t = f"{line} {word}" if line else word
            if line and f.getlength(t) + 6 > max_w:
                out.append(line)
                t = word
            line = t
        out.append(line)
    return out


def fit(lines, max_w, max_h, sizes, fonts=(SANS_BOLD, NARROW_BOLD), gap=-2, just="c", wrap=False):
    """First Lettering in order whose ink fits max_w x max_h; the regular font is tried before the narrow one at
    each size. just: c = lines centred on each other, l = left-justified. wrap: `lines` are paragraphs, word-wrapped
    to max_w at each size tried."""
    for size in sizes:
        for font in fonts:
            t = Lettering(wrap_words(lines, font, size, max_w) if wrap else lines, font, size, gap, just)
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
# colour, no rim, e.g. the coloured 一二三 marks of 239; s = scroll: t with each '/' piece a paragraph, word-wrapped
# to the box, for the 4-bit story scrolls 87/167, which EVENT pans rightward (the image's right end enters first,
# so their paragraphs are laid out right to left, one box each; graphics.md §Story scrolls); u = o set along the
# box's height and turned to read top to bottom, for the narrow vertical location strips 222-227/251/253; q = b
# set along the box's height and turned to read top to bottom, for 180's white-on-dark columns (翌日 caption, N3));
# g = w whose mask also takes the grey antialias (unsaturated from lum 56), for the game-over paragraphs (VLZ group)
# over dark red art with no grey of its own (not over the brown 滅/失 kanji); e = b whose ground is the commonest
# colour on the erase rect's border, for a label with no plate whose ink fills most of the rect (KSSTATE2 消耗率);
# m = b whose ground is taken from the rect's border (as e), set in the 3x5 pixel font PIX (crisp, no antialias),
# for cells too small for the TTF faces (KAKU duel HUD
# status cells 16x16, command menu rows 8 px; '[' / ']' draw the shield / sword icons that stand for 防 / 攻);
# a = b whose ground is taken from the rect's border (as e), for a label half over the see-through ground (KSSTATE
# 小中大 on the wooden wedges).

# 3x5 capitals and digits (own design), a few wider letters and two 7-row icons; '#' = ink.
PIX = {c: rows.split() for c, rows in {
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##", "D": "##. #.# #.# #.# ##.",
    "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..", "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#",
    "I": "# # # # #", "J": "..# ..# ..# #.# .#.", "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###",
    "M": "#.# ### #.# #.# #.#", "N": "#..# ##.# #.## #..# #..#", "O": ".#. #.# #.# #.# .#.",
    "P": "##. #.# ##. #.. #..", "Q": ".#. #.# #.# ##. .##", "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.",
    "T": "### .#. .#. .#. .#.", "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.", "W": "#.# #.# #.# ### #.#",
    "X": "#.# #.# .#. #.# #.#", "Y": "#.# #.# .#. .#. .#.", "Z": "### ..# .#. #.. ###",
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###", "3": "##. ..# .#. ..# ##.",
    "4": "#.# #.# ### ..# ..#", "5": "### #.. ##. ..# ##.", "6": ".## #.. ### #.# ###", "7": "### ..# .#. .#. .#.",
    "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ##.", "+": "... .#. ### .#. ...", "-": "... ... ### ... ...",
    "!": "# # # . #", ".": ". . . . #", " ": ".. .. .. .. ..", "／": "..# ..# .#. #.. #..",  # a slash (plain / splits lines)
    "[": "####### #.....# #.###.# #.###.# .#.#.#. ..#.#.. ...#...",
    "]": ".....## ....### ...###. #.###.. .###... ..#.... .#.#...",
}.items()}


def pixel_text(lines):
    """Coverage (0/1 float array) of `lines` in PIX, 1 px between letters and between lines, lines centred."""
    import numpy as np
    ims = []
    for line in lines:
        glyphs = [PIX[c] for c in line.upper()] or [PIX[" "]]   # empty: the rect is only cleared
        h = max(len(g) for g in glyphs)
        w = sum(len(g[0]) for g in glyphs) + len(glyphs) - 1
        im = np.zeros((h, w))
        x = 0
        for g in glyphs:
            top = (h - len(g)) // 2 if len(g) > 5 or h == 5 else h - len(g)  # icons centred, letters on the baseline
            for yy, row in enumerate(g):
                for xx, ch in enumerate(row):
                    if ch == "#":
                        im[top + yy, x + xx] = 1
            x += len(g[0]) + 1
        ims.append(im)
    w = max(i.shape[1] for i in ims)
    out = np.zeros((sum(i.shape[0] for i in ims) + len(ims) - 1, w))
    y = 0
    for i in ims:
        x = (w - i.shape[1]) // 2
        out[y:y + i.shape[0], x:x + i.shape[1]] = i
        y += i.shape[0] + 1
    return out


CARDS = GFX / "cards.tsv"
WHITE, DARK = (248, 248, 248), (16, 8, 8)
CARD_STYLE = {"w": (WHITE, DARK), "k": (DARK, WHITE), "o": (WHITE, DARK), "u": (WHITE, DARK), "g": (WHITE, DARK),
              "x": (None, DARK)}   # (ink, rim)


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
    if style == "g":                        # pale grey ink and its grey antialias on dark saturated art (game over)
        core = (lum >= 56) & (sat < 40)
    if style in ("o", "u"):                 # white ink with a thick black outline on dark art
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
    text_card = piece["style"] in ("t", "s")
    just = "l" if piece["align"] == "l" and text_card else "c"
    vert = piece["style"] in ("v", "u", "q")  # set along the box's height, turned to read top to bottom
    fw, fh = (bh, bw) if vert else (bw, bh)
    low = 8 if piece["style"] == "u" else 9   # the boss plates' 24 px columns take two lines only at 9
    if piece["style"] in ("m", "h"):
        cov = pixel_text(piece["en"].split("/"))
        assert cov.shape[1] <= bw and cov.shape[0] <= bh, ("does not fit", piece["en"], cov.shape, piece["box"])
    else:
        t = fit(piece.get("lines") or piece["en"].split("/"), fw - 2, fh - 2, range(piece["size"], low, -1),
                gap=-2 if text_card else 0, just=just, wrap=piece["style"] == "s")
        cov = np.asarray(t.im, float) / 255
    if vert:
        cov = np.rot90(cov, -1)
    th, tw = cov.shape
    x0 = {"l": bx + 1, "c": bx + (bw - tw) // 2, "r": bx + bw - 1 - tw}[piece["align"]]
    y0 = by + (bh - th) // 2
    if text_card:                             # the block centred; align chose the lines' justification
        x0 = bx + (bw - tw) // 2
    if piece["style"] in ("t", "s", "d", "b", "q", "e", "r", "i", "n", "v", "c", "m", "h", "a"):  # no rim: `ink` on ground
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
    """(w, h, mode, clut, indices one byte per pixel) of the card with every piece erased and lettered. 4-bit cards
    (mode 0: the story scrolls 87/167) come back unpacked too: pack4 them before encoding."""
    import numpy as np
    w, h, mode, clut, raw = dve.decode_raw(blob)
    if not mode:
        raw = bytes(v for b in raw for v in (b & 15, b >> 4))
    idx = np.frombuffer(raw, np.uint8).reshape(h, w)
    return w, h, mode, clut, render_card_pixels(idx, clut, pieces)


def render_card_pixels(idx, clut, pieces, clear0=False):
    """New indices (h x w uint8) of the image `idx` (CLUT `clut`, PS1 15-bit words) with every piece erased and
    lettered: the cards renderer for any decoded image (DVE cards, VLZ images). clear0: index 0 is see-through (VLZ
    sprite sheets: KAKU draws it transparent, whatever its CLUT word): a cleared rect whose ground is index 0 is
    lettered over black, so the antialias edges go dark rather than toward index 0's colour, and stays index 0."""
    import numpy as np
    h, w = idx.shape
    pal = np.array([_rgb(c) for c in clut], np.uint8)
    rgb = pal[idx]
    used = set(np.unique(idx).tolist())
    mask = np.zeros((h, w), bool)
    clear = np.zeros((h, w), bool)
    pastes = [p for p in pieces if p["style"] == "p"]
    pieces = [p for p in pieces if p["style"] != "p"]
    cleared = ("t", "s", "b", "q", "e", "m", "h", "a")
    for p in pieces:
        if p["style"] in cleared:
            x, y, ww, hh = p["erase"]
            clear[y:y + hh, x:x + ww] = True
        else:
            mask |= text_mask(rgb, p["erase"], p["style"])
    img = inpaint(rgb, mask)
    ink = None
    bgs = []                                  # (rect, background index) of each cleared rect
    for p in pieces:
        if p["style"] not in cleared:
            continue
        x, y, ww, hh = p["erase"]
        sub = idx[y:y + hh, x:x + ww]
        if p["style"] in ("e", "m", "h", "a"):  # the ground on the rect's border (the ink fills most of the rect)
            sub = np.concatenate([sub[0], sub[-1], sub[:, 0], sub[:, -1]])
        if p["style"] == "m":                 # m's ink is the brightest colour: never the ground (うしろ's ink
            lum = pal[sub].astype(int).sum(axis=1)  # covers most of its border)
            sub = sub[lum < lum.max()] if (lum < lum.max()).any() else sub
        if p["style"] == "h":                 # h: m on a mid-tone textured ground whose border is ground + black
            lum = pal[sub].astype(int).sum(axis=1)  # shadow: neither a near-black nor a near-white is the ground
            keep = (lum > 96) & (lum < 600)
            sub = sub[keep] if keep.any() else sub
        vals, cnt = np.unique(sub, return_counts=True)
        bg = vals[cnt.argmax()]               # the rect's own ground (b plates sit on art)
        img[y:y + hh, x:x + ww] = (0, 0, 0) if clear0 and bg == 0 else pal[bg]
        bgs.append((p["erase"], bg))
    if clear.any():
        sub = rgb[clear].astype(int)
        grey = sub[(sub.max(axis=1) - sub.min(axis=1)) < 32]
        ink = tuple(grey[grey.sum(axis=1).argmax()])
        mask |= clear
    for p in pieces:
        x, y, ww, hh = p["erase"]
        sub = rgb[y:y + hh, x:x + ww].reshape(-1, 3).astype(int)
        if clear0:                            # index 0 is see-through, never the ink
            sub = sub[idx[y:y + hh, x:x + ww].reshape(-1) != 0]
        pink = ink
        if p["style"] in ("d", "n", "v"):     # the darkest colour of the Japanese ink
            pink = tuple(sub[sub.sum(axis=1).argmin()])
        if p["style"] in ("b", "q", "m", "h", "a"):  # the brightest colour of the Japanese ink (coloured plates)
            pink = tuple(sub[sub.sum(axis=1).argmax()])
        if p["style"] == "e":                 # the commonest colour that is not the ground
            g = pal[next(b for r, b in bgs if r == p["erase"])].astype(int)
            vals, cnt = np.unique(sub[(sub != g).any(axis=1)], axis=0, return_counts=True)
            pink = tuple(vals[cnt.argmax()])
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
        ground = (0, 0, 0) if clear0 and bg == 0 else pal[bg]
        reg[(img[y:y + hh, x:x + ww] == ground).all(axis=2)] = bg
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
    return new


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
        if not mode:                          # 4-bit: DVE only (DVEB is an 8-bit form)
            out[i] = dve.encode(w, h, mode, clut, pack4(pix.tobytes()), blob[12:16])
            continue
        a = dve.encode(w, h, mode, clut, pix.tobytes(), blob[12:16])
        b = dveb(w, h, mode, clut, pix.tobytes(), blob[12:16])
        out[i] = min(a, b, key=len)
    return out


# ---- group: vlz (VLZ2/VLZ3 images: OPENING/KAKU/PUPPET/ZMAP; codec tools/vlzenc.py, graphics.md §VLZ format) ----
#
# gfx/vlz.tsv: file (disc path), offset (hex, of the VLZ block in the file), then the cards columns (jp, en, erase,
# box, align, size, style; same styles and renderer). A file that is one VLZ block (*.VLY) is replaced whole; an
# offset-table pack (u32 offsets, count = first offset / 4: GAMEOVER.DAT, OPENING*.DAT, ZMAP/ETC.DAT) is rebuilt
# with its blocks back to back, each 4-aligned. The file must not grow (the loaders read it into a fixed buffer).

VLZ_TSV = GFX / "vlz.tsv"


def vlz_rows():
    out = {}
    rect = lambda s: tuple(int(v) for v in s.split(","))  # noqa: E731
    for r in [l.rstrip("\n").split("\t") for l in VLZ_TSV.open(encoding="utf-8")][1:]:
        assert len(r) == 9, r
        out.setdefault((r[0], int(r[1], 16)), []).append(
            dict(jp=r[2], en=r[3], erase=rect(r[4]), box=rect(r[5]), align=r[6], size=int(r[7]), style=r[8]))
    return out


def vlz_image(blob):
    """(w, h, indices h x w uint8, CLUT as the decoder builds it: PS1 15-bit words, colour 0 -> 1, and entries
    0, 16, .., 240 -> 0 when u16 0x18 is 0). The STP bits (VLZ3) do not change colours and are left out."""
    import numpy as np
    import vlzenc
    w, h, pix, _ = vlzenc.decode(blob)
    off, = struct.unpack_from("<I", blob, 0x20)
    ncol = struct.unpack_from("<H", blob, 0x50)[0] if blob[:4] == b"VLZ3" else 256
    clut = []
    for k in range(ncol):
        r, g, b = blob[off + 3 * k:off + 3 * k + 3]
        clut.append((r >> 3) | (g >> 3) << 5 | (b >> 3) << 10 or 1)
    if not struct.unpack_from("<H", blob, 0x18)[0]:
        for k in range(0, ncol, 16):
            clut[k] = 0
    return w, h, np.frombuffer(pix, np.uint8).reshape(h, w), clut + [1] * (256 - ncol)


def vlz_render(blob, pieces):
    """New VLZ block: the image relettered with the cards renderer, encoded on the original header and CLUT."""
    import vlzenc
    _w, _h, idx, clut = vlz_image(blob)
    # clear0 stays False: the KAKU sheets letter cleanly without it (session 50, docs/screenshots/phase8/kaku_hud.png);
    # the s49 HUD loss was the encoder dropping the UAD table (vlzenc.uad), not clear0
    new = render_card_pixels(idx, clut, pieces, clear0=False)
    return vlzenc.encode(blob, new.tobytes())[0]


def vlz_entries(data):
    """[(offset, end)] of a pack's entries, or [(0, len)] for a file that is one VLZ block."""
    if data[:4] in (b"VLZ2", b"VLZ3"):
        return [(0, len(data))]
    n = struct.unpack_from("<I", data, 0)[0] // 4
    offs = list(struct.unpack_from("<%dI" % n, data, 0))
    assert offs == sorted(offs) and offs[-1] <= len(data), "not an offset-table pack"
    return list(zip(offs, offs[1:] + [len(data)]))


def vlz_pack(data, repl):
    """The file with blocks {entry offset: new block} swapped in."""
    ents = vlz_entries(data)
    if ents == [(0, len(data))]:
        return repl.get(0, data)
    out = bytearray(4 * len(ents))
    for k, (o, e) in enumerate(ents):
        struct.pack_into("<I", out, 4 * k, len(out))
        out += repl.get(o, data[o:e])
        while len(out) % 4 and k + 1 < len(ents):
            out.append(0)
    return bytes(out)


# Executables with a VLZ block inside (EVENT.BIN 0x28468: the council money plate, [bag] digits 枚). The block is
# rewritten in place over the text build's copy of the file, zero-filled to the original block's size; romdiff
# allows exactly those bytes (vlz_spans) and build.verify_bins checks the block decodes to the same size and CLUT.
VLZ_EMBED = {"EVENT.BIN"}


def vlz_files():
    """Files rebuilt whole as VLZ packs (the embedded ones are checked by vlz_spans instead)."""
    return {rel for rel, _ in vlz_rows()} - VLZ_EMBED if VLZ_TSV.exists() else set()


def vlz_spans(rel, orig):
    """[(start, end)] of the VLZ blocks gfx/vlz.tsv rewrites in place in an executable."""
    import vlzenc
    if rel not in VLZ_EMBED or not VLZ_TSV.exists():
        return []
    return [(off, off + vlzenc.block_size(orig[off:])) for r, off in vlz_rows() if r == rel]


def vlz_patch(tree, prior=None):
    """{disc path: new bytes} for every file in gfx/vlz.tsv (`prior`: the text build's copies of embedded files)."""
    import vlzenc
    by_file = {}
    for (rel, off), pieces in vlz_rows().items():
        data = (tree / rel).read_bytes()
        by_file.setdefault(rel, {})[off] = vlz_render(data[off:], pieces)
    out = {}
    for rel, r in by_file.items():
        orig = (tree / rel).read_bytes()
        if rel not in VLZ_EMBED:
            out[rel] = vlz_pack(orig, r)
            continue
        buf = bytearray((prior or {}).get(rel) or orig)
        for off, blk in r.items():
            n = vlzenc.block_size(orig[off:])
            assert len(blk) <= n, f"vlz: {rel}@{off:#x} grew from {n} to {len(blk)} bytes"
            assert buf[off:off + n] == orig[off:off + n], f"vlz: {rel}@{off:#x} already patched by the text build"
            buf[off:off + n] = blk + bytes(n - len(blk))
        out[rel] = bytes(buf)
    return out


def verify_vlz(rel, orig, new):
    """Problems with a rebuilt VLZ file: same entry count, untouched entries byte for byte, changed ones decode to
    the original's size and CLUT, and the file is not larger."""
    errs = []
    if len(new) > len(orig):
        errs.append(f"{rel}: grew from {len(orig)} to {len(new)} bytes")
    a, b = vlz_entries(orig), vlz_entries(new)
    if len(a) != len(b):
        return errs + [f"{rel}: {len(b)} entries, original {len(a)}"]
    for (oa, ea), (ob, eb) in zip(a, b):
        x, y = orig[oa:ea], new[ob:eb]
        if x.rstrip(b"\0") == y.rstrip(b"\0"):
            continue
        try:
            w, h, _, clut = vlz_image(x)
            w2, h2, _, clut2 = vlz_image(y)
        except Exception as e:  # noqa: BLE001 - any decoder fault is a broken block
            errs.append(f"{rel}@{oa:#x}: does not decode ({e})")
            continue
        if (w, h, clut) != (w2, h2, clut2):
            errs.append(f"{rel}@{oa:#x}: size/CLUT changed")
    return errs


def vlz_preview(tree):
    """work/gfx/out/vlz/<file>_<off>.png: original above English, 2x."""
    from PIL import Image
    d = OUT / "vlz"
    d.mkdir(parents=True, exist_ok=True)
    rows = vlz_rows()
    for (rel, off), pieces in rows.items():
        blob = (tree / rel).read_bytes()[off:]
        ims = []
        for b in (blob, vlz_render(blob, pieces)):
            w, h, idx, clut = vlz_image(b)
            to_rgb_png(w, h, idx.tobytes(), clut, d / "_tmp.png")
            ims.append(Image.open(d / "_tmp.png").convert("RGB"))
        w, h = ims[0].size
        sheet = Image.new("RGB", (w, 2 * h + 4), (60, 0, 60))
        sheet.paste(ims[0], (0, 0))
        sheet.paste(ims[1], (0, h + 4))
        name = rel.replace("/", "_").rsplit(".", 1)[0]
        sheet.resize((w * 2, sheet.height * 2), Image.NEAREST).save(d / f"{name}_{off:x}.png")
    print(f"vlz: {len(rows)} images -> {d}")


# ---- group: staff (STAFF.CHM credit plates, 192x16 4-bit; graphics.md §Credits) ----
#
# STAFF.CHM is not a CHM of (offset, size) pairs: it is a u32 offset table (443 slots: 20 illustrations 160x168,
# slot 20 the 完 card 88x88, slots 30-442 one 192x16 plate each; slots 0/11/21-29 share one block), then the DVE
# blocks back to back. gfx/staff.tsv: slot, jp, en, style (cards styles: b = name on black, w = heading on its
# green glow); the whole plate is the erase rect, the English is centred in it.

STAFF = GFX / "staff.tsv"


def staff_table(data):
    n = struct.unpack_from("<I", data, 0)[0] // 4
    return list(struct.unpack_from("<%dI" % n, data, 0))


def staff_blocks_of(data):
    """{offset: block} for every distinct offset in the table (a block runs to the next one)."""
    offs = sorted(set(staff_table(data))) + [len(data)]
    return {o: data[o:offs[k + 1]] for k, o in enumerate(offs[:-1])}


def staff_rows():
    rows = [l.rstrip("\n").split("\t") for l in STAFF.open(encoding="utf-8")][1:]
    for r in rows:
        assert len(r) == 4, r
    return {int(r[0]): dict(jp=r[1], en=r[2], style=r[3]) for r in rows if r[2]}


STAFF_SEAL = (18, 18, 38, 34)   # the 完 card's kanji, inside its red seal (centre ~36,35, radius ~31)
STAFF_SIZE = 11   # 12 grew the archive by 4 KB (it must not grow); 11 is near the Japanese plates' own height


def staff_render(blob, row):
    w, h = struct.unpack_from("<2H", blob, 4)
    if w == 192:    # a plate: one line, '/' is text here (A/R Studio)
        piece = dict(jp=row["jp"], en=row["en"], lines=[row["en"]], erase=(0, 0, w, h), box=(1, 0, w - 2, h),
                     align="c", size=STAFF_SIZE, style=row["style"])
    else:           # the 完 card (88x88, white brush on a red seal): '/' breaks lines, inside the seal only
        piece = dict(jp=row["jp"], en=row["en"], erase=STAFF_SEAL, box=STAFF_SEAL, align="c", size=16,
                     style=row["style"])
    w, h, mode, clut, pix = render_card_image(blob, [piece])
    raw = pack4(pix.tobytes()) if not mode else pix.tobytes()
    return dve.encode(w, h, mode, clut, raw, blob[12:16])


def staff_build(data):
    """STAFF.CHM with every staff.tsv slot's plate relettered: blocks rewritten in their original order, the table
    pointed at the new offsets (shared blocks stay shared)."""
    tab = staff_table(data)
    blocks = staff_blocks_of(data)
    new = {}
    for slot, row in staff_rows().items():
        o = tab[slot]
        assert tab.count(o) == 1, f"staff slot {slot} shares its block"
        new[o] = staff_render(blocks[o], row)
    out = bytearray(len(tab) * 4)
    where = {}
    for o in sorted(blocks):
        if len(out) < o and not where:          # keep the original header padding
            out += bytes(o - len(out))
        b = new.get(o, blocks[o])
        b += bytes(-len(b) % 4)
        where[o] = len(out)
        out += b
    struct.pack_into("<%dI" % len(tab), out, 0, *(where[o] for o in tab))
    return bytes(out)


def verify_staff(rel, orig, new):
    """STAFF.CHM: same slot count and sharing, untouched slots byte for byte, relettered ones decode to the same
    size/mode/CLUT, and the file does not grow (it is under WHOLE_MAX: maybe loaded whole)."""
    ta, tb = staff_table(orig), staff_table(new)
    if len(ta) != len(tb):
        return [f"{rel}: {len(tb)} slots, original {len(ta)}"]
    errs = []
    if len(new) > len(orig):
        errs.append(f"{rel}: grew from {len(orig)} to {len(new)} bytes")
    if [ta.index(o) for o in ta] != [tb.index(o) for o in tb]:
        errs.append(f"{rel}: slot sharing changed")
    ba, bb = staff_blocks_of(orig), staff_blocks_of(new)
    for i, (oa, ob) in enumerate(zip(ta, tb)):
        x, y = ba[oa], bb[ob]
        if x == y or x.rstrip(b"\0") == y.rstrip(b"\0"):
            continue
        try:
            w, h, m, clut, _ = dve.decode_raw(x)
            w2, h2, m2, clut2, _ = dve.decode_raw(y)
        except Exception as e:  # noqa: BLE001 - any decoder fault is a broken block
            errs.append(f"{rel} slot {i}: does not decode ({e})")
            continue
        if (w, h, m, clut) != (w2, h2, m2, clut2):
            errs.append(f"{rel} slot {i}: size/mode/CLUT changed")
    return errs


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
    """Inpaint the vertical text off the red disc, then letter LOADING across it in the text's own greys.
    The disc is an ellipse (63 px wide, ~57 tall: PS1 pixels are not square), so each covered pixel takes the
    colour of its point turned 90 degrees round the fitted ellipse, which lands on the uncovered side of the
    disc; a circular radius copied the wrong ring onto the strip's top and bottom (lumps, no rim line)."""
    import math
    import numpy as np
    bpp, w, h, clut, p, n = tim_parts(data, LOAD_CARD)
    assert (bpp, w, h) == (8, 64, 96)
    pix = list(data[p:p + n])
    rgb = [_rgb(c) for c in clut]
    grey = lambda i: max(rgb[i]) - min(rgb[i]) < 40 and max(rgb[i]) >= 64  # noqa: E731 - text greys
    # the whole text column (grey pixels' x range + 2): its reddish antialias rims are not grey
    xs = [x for y in range(h) for x in range(w) if grey(pix[y * w + x])]
    cx0, cx1 = min(xs) - 2, max(xs) + 2
    text = {(x, y) for y in range(h) for x in range(cx0, cx1 + 1)}
    red = lambda x, y: 0 <= x < w and 0 <= y < h and rgb[pix[y * w + x]][0] > 60  # noqa: E731
    # fit the ellipse A x^2 + B y^2 + C x + D y = 1 to the disc's edge pixels outside the text column
    edge = [(x + 0.5 * dx, y + 0.5 * dy) for y in range(h) for x in range(w) if (x, y) not in text and red(x, y)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not red(x + dx, y + dy)]
    m = np.array([(x * x, y * y, x, y) for x, y in edge], float)
    a, b, c, d = np.linalg.lstsq(m, np.ones(len(edge)), rcond=None)[0]
    cx, cy = -c / (2 * a), -d / (2 * b)
    k = 1 + a * cx * cx + b * cy * cy
    ax, ay = math.sqrt(k / a), math.sqrt(k / b)

    old = pix[:]
    for x, y in text:
        u, v = (x - cx) / ax, (y - cy) / ay
        sx, sy = round(cx - v * ax), round(cy + u * ay)     # the side of the disc for the strip's top/bottom
        if not (0 <= sx < w and 0 <= sy < h) or (sx, sy) in text:
            sx, sy = round(cx + v * ax), round(cy - u * ay)  # the other side
        if not (0 <= sx < w and 0 <= sy < h) or (sx, sy) in text:
            sx, sy = cx0 - 1, y                              # the centre turns into the strip: flat red beside it
        pix[y * w + x] = old[sy * w + sx]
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


# ---- group: seals (TACTDATA/NM*.LZD: 64x64 4-bit TIMs, a tilted hanko frame with the unit's name in it) ----
#
# gfx/seals.tsv: file, jp, en. Each CLUT is a ramp from black (0, transparent) to the ink (15), so coverage maps
# straight to an index. The frame is the minimum-area rectangle round the ink; everything more than SEAL_RIM px
# inside it is cleared and the English is set along the long axis (reading top to bottom, glyph tops to the right),
# turned with the seal's tilt. The same TSV carries the 128x64 result banners (VICTORY / DEFEAT / ESCAPE.LZD,
# render_tact_banner).

SEALS = GFX / "seals.tsv"
SEAL_RIM = 4          # frame line plus its antialias, measured in from the rectangle's edge
SEAL_PAD = 2          # clear room between the frame and the lettering


def seals_rows():
    rows = [l.rstrip("\n").split("\t") for l in SEALS.open(encoding="utf-8")][1:]
    for r in rows:
        assert len(r) == 3, r
    return {r[0]: r[2] for r in rows if r[2]}


def seal_frame(pts):
    """(centre x, y, long-axis unit vector pointing down, long length, short length) of the minimum-area rectangle
    round pts (an N x 2 array of x, y), tried every 0.25 degree."""
    import numpy as np
    best = None
    for k in range(-180, 181):
        a = np.radians(k / 4)
        u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        pu, pv = pts @ u, pts @ v
        area = (pu.max() - pu.min()) * (pv.max() - pv.min())
        if best is None or area < best[0]:
            best = (area, u, v, pu.min(), pu.max(), pv.min(), pv.max())
    _, u, v, u0, u1, v0, v1 = best
    c = u * (u0 + u1) / 2 + v * (v0 + v1) / 2
    lu, lv = u1 - u0, v1 - v0
    axis, along, across = (u, lu, lv) if lu > lv else (v, lv, lu)
    if axis[1] < 0:
        axis = -axis
    return c[0], c[1], axis, along, across


def render_seal(tim, en):
    """New TIM bytes: the seal with its name cleared and `en` lettered along it."""
    import math
    import numpy as np
    from PIL import Image
    bpp, w, h, clut, p, n = tim_parts(tim, 0)
    assert (bpp, w, h) == (4, 64, 64), (bpp, w, h)
    pix = np.array([v for b in tim[p:p + n] for v in (b & 15, b >> 4)], np.uint8).reshape(h, w)
    ys, xs = np.nonzero(pix)
    cx, cy, axis, along, across = seal_frame(np.stack([xs + 0.5, ys + 0.5], 1).astype(float))
    side = np.array([-axis[1], axis[0]])
    gy, gx = np.mgrid[0:h, 0:w]
    du = (gx + 0.5 - cx) * axis[0] + (gy + 0.5 - cy) * axis[1]
    dv = (gx + 0.5 - cx) * side[0] + (gy + 0.5 - cy) * side[1]
    inside = (abs(du) < along / 2 - SEAL_RIM) & (abs(dv) < across / 2 - SEAL_RIM)
    pix[inside] = 0
    room_l = int(along - 2 * (SEAL_RIM + SEAL_PAD))
    room_s = int(across - 2 * (SEAL_RIM + SEAL_PAD))
    t = fit([en], room_l, room_s, range(16, 7, -1), (SANS_BOLD, NARROW_BOLD), gap=0)
    if t.size < 12 and " " in en:             # "Kukone Army" came out 8 px on one line: two lines across the seal
        t2 = fit(en.split(" ", 1), room_l, room_s, range(16, 7, -1), (SANS_BOLD, NARROW_BOLD), gap=-2)
        t = t2 if t2.size > t.size else t
    angle = math.degrees(math.atan2(-axis[1], axis[0]))        # PIL turns counter-clockwise on screen
    im = t.im.rotate(angle, resample=Image.BICUBIC, expand=True)
    cov = np.asarray(im, float) / 255
    th, tw = cov.shape
    x0, y0 = int(round(cx - tw / 2)), int(round(cy - th / 2))
    for y in range(th):
        for x in range(tw):
            c = cov[y, x]
            if c > 0.06 and 0 <= y0 + y < h and 0 <= x0 + x < w and inside[y0 + y, x0 + x]:
                pix[y0 + y, x0 + x] = max(pix[y0 + y, x0 + x], min(15, int(round(c * 15))))
    flat = pix.reshape(-1)
    out = bytearray(tim)
    out[p:p + n] = bytes(int(flat[i]) | int(flat[i + 1]) << 4 for i in range(0, len(flat), 2))
    return bytes(out)


def render_tact_banner(tim, en):
    """New TIM bytes for a 128x64 TACT result banner (勝利 / 敗北: red brush text with a dark drop shadow on the grey
    panel, index 9, inside a red double frame): the panel is cleared and `en` lettered in the same red and shadow."""
    import numpy as np
    bpp, w, h, clut, p, n = tim_parts(tim, 0)
    assert (bpp, w, h) == (4, 128, 64), (bpp, w, h)
    pix = np.array([v for b in tim[p:p + n] for v in (b & 15, b >> 4)], np.uint8).reshape(h, w)
    # the panel: between the inner frame lines (rows/columns mostly not panel grey) nearest the middle; the grey
    # also makes the frame's drop shadow outside, so its bounding box is too big
    panel = pix == BANNER_PANEL
    line_r = panel.mean(axis=1) < 0.1                 # 0.3 took a heavy stroke row of 北 for a frame line
    y0 = max(y for y in range(h // 2) if line_r[y]) + 1
    y1 = min(y for y in range(h // 2, h) if line_r[y]) - 1
    line_c = panel[y0:y1 + 1].mean(axis=0) < 0.1      # a frame line is solid down the panel; strokes are not
    x0 = max(x for x in range(20) if line_c[x]) + 1  # frame lines are near the edges (北's stem is solid too)
    x1 = min(x for x in range(w - 20, w) if line_c[x]) - 1
    pix[y0:y1 + 1, x0:x1 + 1] = BANNER_PANEL
    for y in (y0 - 1, y1 + 1):                        # 敗北's strokes and shadow cross the inner lines: redraw them
        vals, cnt = np.unique(pix[y, x0:x1 + 1], return_counts=True)
        pix[y, x0:x1 + 1] = vals[cnt.argmax()]
    t = fit([en], x1 - x0 - 8, y1 - y0 - 5, range(28, 9, -1), (SANS_BOLD,), gap=0)
    cov = np.asarray(t.im, float) / 255
    th, tw = cov.shape
    tx, ty = x0 + (x1 - x0 + 1 - tw) // 2, y0 + (y1 - y0 + 1 - th) // 2
    for dx, dy, levels in ((1, 1, ((0.3, BANNER_SHADOW),)), (0, 0, BANNER_INK)):
        for y in range(th):
            for x in range(tw):
                for lim, idx in levels:
                    if cov[y, x] >= lim:
                        pix[ty + y + dy, tx + x + dx] = idx
                        break
    flat = pix.reshape(-1)
    out = bytearray(tim)
    out[p:p + n] = bytes(int(flat[i]) | int(flat[i + 1]) << 4 for i in range(0, len(flat), 2))
    return bytes(out)


BANNER_PANEL, BANNER_SHADOW = 9, 11              # (24,24,24) panel; (8,0,0) shadow
BANNER_INK = ((0.6, 1), (0.35, 4), (0.15, 7))    # red (192,0,32), then two darker reds toward the panel


def seals_patch(tree):
    """{disc path: new .LZD bytes} for every seal in gfx/seals.tsv."""
    import lzd
    out = {}
    for f, en in seals_rows().items():
        rel = f"TACTDATA/{f}"
        if not (tree / rel).exists():
            continue
        tim = lzd.decompress((tree / rel).read_bytes())[0]
        render = render_tact_banner if tim_parts(tim, 0)[1] == 128 else render_seal
        out[rel] = lzd.compress(render(tim, en))
    return out


def verify_tim_lzd(rel, orig, new):
    """Problems with a re-lettered .LZD TIM: it must decompress whole to the original's length with the same TIM
    header and CLUT (only pixel bytes may change)."""
    import lzd
    try:
        a, (b, used) = lzd.decompress(orig)[0], lzd.decompress(new)
    except Exception as e:  # noqa: BLE001 - any decoder fault is a broken file
        return [f"{rel}: does not decompress ({e})"]
    if used != len(new):
        return [f"{rel}: {len(new) - used} trailing bytes after the compressed data"]
    if len(a) != len(b):
        return [f"{rel}: decompresses to {len(b)} bytes, original {len(a)}"]
    *_, p, _n = tim_parts(a, 0)
    if a[:p] != b[:p]:
        return [f"{rel}: TIM header or CLUT changed"]
    return []


# ---- group: versus (the 対 between the two cards of the TACT -> KAKU duel intro) ----
# TACTDATA/TCCMN.LZD, decompressed: section 2 (image records u16 flag, u16 ?, u32 size, x, y, w, h, then pixels)
# holds a 48x48 4-bit image for VRAM 576,64 (record 0x2F8 of the section: 0, 1392, 1152, 576, 64, 12, 48). The
# CLUT is a warm ramp and the gradient is in the indices: 15 (yellow) at the top down to 5 (red) at the foot, lower
# indices for the darker antialiased edges, 0 clear. Found by VRAM dumps on `game_over` f16700 (tools/lua/
# probe_vram.lua) and a shape match; the text build rewrites TCCMN's text sections, so this writes over its copy.
TCCMN = "TACTDATA/TCCMN.LZD"
VERSUS_OFF, VERSUS_W, VERSUS_H = 0xDD08, 48, 48
VERSUS_SHA1 = "768071235b2175c8252cefa856fee9c51daaeae4"   # the original 1152 bytes (checked: the right block)
VERSUS = "VS"


def versus_ramp(pix):
    """Per-row index of the original's solid strokes: the median of its 3 brightest pixels in each row with ink."""
    import numpy as np
    ramp = []
    for row in pix:
        ink = np.sort(row[row > 0])
        ramp.append(int(np.median(ink[-3:])) if len(ink) else 0)
    ramp = np.array(ramp, float)
    have = np.nonzero(ramp)[0]
    return np.interp(np.arange(len(ramp)), have, ramp[have])


def render_versus(block, en=VERSUS):
    """New 1152 bytes for the 48x48 image: `en` in PT Sans Bold, sheared like a brush stroke, each pixel's index
    the original's row ramp times its coverage (antialiased edges take the lower, darker indices)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    w, h = VERSUS_W, VERSUS_H
    pix = np.array([v for b in block for v in (b & 15, b >> 4)], np.uint8).reshape(h, w)
    ramp = versus_ramp(pix)
    rows = np.nonzero(pix.any(axis=1))[0]
    top, foot = int(rows[0]), int(rows[-1])
    scale = 4
    for size in range(44, 20, -1):
        f = ImageFont.truetype(str(SANS_BOLD), size * scale)
        im = Image.new("L", (w * 2 * scale, h * 2 * scale), 0)
        ImageDraw.Draw(im).text((w * scale // 2, h * scale // 2), en, font=f, fill=255)
        im = im.transform(im.size, Image.AFFINE, (1, -0.22, 0.22 * im.height / 2, 0, 1, 0), Image.BICUBIC)
        im = im.crop(im.getbbox())
        tw, th = -(-im.width // scale), -(-im.height // scale)
        if tw <= w - 4 and th <= foot - top + 1:
            break
    im = im.resize((tw, th), Image.LANCZOS)
    cov = np.asarray(im, float) / 255
    out = np.zeros((h, w), np.uint8)
    x0, y0 = (w - tw) // 2, top + (foot - top + 1 - th) // 2
    for y in range(th):
        for x in range(tw):
            c = cov[y, x]
            if c >= 0.12:
                out[y0 + y, x0 + x] = max(1, min(15, round(ramp[y0 + y] * min(1.0, c * 1.25))))
    flat = out.reshape(-1)
    return bytes(int(flat[i]) | int(flat[i + 1]) << 4 for i in range(0, len(flat), 2))


def versus_patch(tree, prior=None):
    """{TCCMN path: new .LZD bytes}: the text build's TCCMN (or the disc's) with the 対 image redrawn."""
    import hashlib
    import lzd
    src = (prior or {}).get(TCCMN) or (tree / TCCMN).read_bytes()
    dec = bytearray(lzd.decompress(src)[0])
    orig = lzd.decompress((tree / TCCMN).read_bytes())[0]
    block = orig[VERSUS_OFF:VERSUS_OFF + VERSUS_W * VERSUS_H // 2]
    assert hashlib.sha1(block).hexdigest() == VERSUS_SHA1, "TCCMN: the 対 image is not where expected"
    dec[VERSUS_OFF:VERSUS_OFF + len(block)] = render_versus(block)
    return {TCCMN: lzd.compress(bytes(dec))}


def versus_spans():
    """Decompressed TCCMN byte span the versus group may change (build.verify_bins)."""
    return [(VERSUS_OFF, VERSUS_OFF + VERSUS_W * VERSUS_H // 2)]


# ---- group: staff-roll glow (STAFF_BG.DVE) ----
# STAFF.BIN's line table (0x80091FEC, 413 x (type, delay)) gives each credit line a type: 0 name, 1 section
# (Production Staff..), 2 role heading, 3 company. A non-zero type draws a second, additive 192x16 sprite over
# the plate from STAFF_BG.DVE (192x48 8-bit, loaded to VRAM 512,0; strip v = (type-1)*16): orange, green, yellow
# glows. The green (x 42-149) and yellow (56-135) strips fit the Japanese headings; the English ones reach
# x 13-178, so those two strips are stretched about the plate centre to GLOW_SPAN (docs/re/graphics.md §Credits).
STAFF_BG = "STAFF_BG.DVE"
GLOW_STRIPS = (1, 2)       # green (headings), yellow (companies); strip 0 (orange) already spans 15-176
GLOW_SPAN = (6, 185)       # new ink extent of the stretched strips (English heading ink: 13-178)


def glow_stretch(raw, w, strip, span=GLOW_SPAN):
    """Rows of 8-bit `strip` (16 rows) resampled (nearest) so its ink spans `span`, centred where it was."""
    out = bytearray(raw)
    rows = range(strip * 16, strip * 16 + 16)
    xs = [x for y in rows for x in range(w) if raw[y * w + x]]
    lo, hi = min(xs), max(xs)
    c = (lo + hi) / 2
    k = (hi - lo) / (span[1] - span[0])
    for y in rows:
        for x in range(w):
            sx = round(c + (x - (span[0] + span[1]) / 2) * k)
            out[y * w + x] = raw[y * w + sx] if 0 <= sx < w else 0
    return bytes(out)


def glow_patch(tree):
    """{STAFF_BG.DVE: new bytes} with the heading and company glows widened."""
    blob = (tree / STAFF_BG).read_bytes()
    w, h, mode, clut, raw = dve.decode_raw(blob)
    assert (w, h, mode) == (192, 48, 4), f"{STAFF_BG}: unexpected image {w}x{h} mode {mode}"
    for s in GLOW_STRIPS:
        raw = glow_stretch(raw, w, s)
    return {STAFF_BG: dve.encode(w, h, mode, clut, raw, blob[12:16])}


def verify_glow(rel, orig, new):
    """STAFF_BG.DVE: decodes to the same size/mode/CLUT, strip 0 unchanged, the stretched strips span GLOW_SPAN."""
    w, h, m, clut, a = dve.decode_raw(orig)
    try:
        w2, h2, m2, clut2, b = dve.decode_raw(new)
    except Exception as e:  # noqa: BLE001 - any decoder fault is a broken block
        return [f"{rel}: does not decode ({e})"]
    if (w, h, m, clut) != (w2, h2, m2, clut2):
        return [f"{rel}: size/mode/CLUT changed"]
    errs = []
    if a[:16 * w] != b[:16 * w]:
        errs.append(f"{rel}: strip 0 changed")
    for s in GLOW_STRIPS:
        xs = [x for y in range(s * 16, s * 16 + 16) for x in range(w) if b[y * w + x]]
        if not xs or min(xs) > GLOW_SPAN[0] + 1 or max(xs) < GLOW_SPAN[1] - 1:
            errs.append(f"{rel}: strip {s} does not span {GLOW_SPAN}")
    return errs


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
    if STAFF.exists() and (tree / "STAFF.CHM").exists():
        out["STAFF.CHM"] = staff_build((tree / "STAFF.CHM").read_bytes())
    rel = exe_name(tree)
    exe = bytearray(prior.get(rel) or (tree / rel).read_bytes())
    for off, b in loading_patch((tree / rel).read_bytes()).items():
        exe[off:off + len(b)] = b
    out[rel] = bytes(exe)
    if SEALS.exists():
        out.update(seals_patch(tree))
    if (tree / TCCMN).exists():
        out.update(versus_patch(tree, prior))
    if (tree / STAFF_BG).exists():
        out.update(glow_patch(tree))
    if VLZ_TSV.exists():
        new = vlz_patch(tree, prior)
        assert not set(new) & set(out), "vlz: a file another group already patches"
        out.update(new)
    return out


def verify(rel, orig, new):
    """Problems with a rebuilt archive: entry count, untouched entries byte for byte, replaced entries decode to the
    original's size, mode and CLUT, and the file does not grow (the loader's buffer is unchecked)."""
    if rel.endswith("STAFF.CHM"):
        return verify_staff(rel, orig, new)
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
        if name == "seals":
            seals_preview(tree)
            continue
        if name == "staff":
            staff_preview(tree)
            continue
        if name == "vlz":
            vlz_preview(tree)
            continue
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


def staff_preview(tree):
    """work/gfx/out/staff/compare_N.png: original | English per plate, 2x, 60 plates a page."""
    from PIL import Image
    orig = (tree / "STAFF.CHM").read_bytes()
    new = staff_build(orig)
    ta, tb = staff_table(orig), staff_table(new)
    ba, bb = staff_blocks_of(orig), staff_blocks_of(new)
    d = OUT / "staff"
    d.mkdir(parents=True, exist_ok=True)
    pairs = []
    for s in sorted(staff_rows()):
        row = []
        for blob in (ba[ta[s]], bb[tb[s]]):
            w, h, m, clut, raw = dve.decode_raw(blob)
            pix = raw if m else bytes(v for b in raw for v in (b & 15, b >> 4))
            to_rgb_png(w, h, pix, clut, d / "_tmp.png")
            row.append(Image.open(d / "_tmp.png").convert("RGB"))
        pairs.append((s, row))
    for page in range(0, len(pairs), 60):
        chunk = pairs[page:page + 60]
        W = max(a.width + b.width for _, (a, b) in chunk) + 4
        H = sum(max(a.height, b.height) + 2 for _, (a, b) in chunk)
        sheet = Image.new("RGB", (W, H), (60, 0, 60))
        y = 0
        for _, (a, b) in chunk:
            sheet.paste(a, (0, y))
            sheet.paste(b, (a.width + 4, y))
            y += max(a.height, b.height) + 2
        sheet.resize((W * 2, H * 2), Image.NEAREST).save(d / f"compare_{page // 60 + 1}.png")
    print(f"staff: {len(pairs)} plates -> {d}  ({len(orig)} -> {len(new)} bytes)")


def seals_preview(tree):
    """work/gfx/out/seals/compare.png: original | English for every seal, 3x, eight pairs a row."""
    import lzd
    import numpy as np
    from PIL import Image
    d = OUT / "seals"
    d.mkdir(parents=True, exist_ok=True)
    pairs = []
    for rel, new in seals_patch(tree).items():
        row = []
        for blob in (lzd.decompress((tree / rel).read_bytes())[0], lzd.decompress(new)[0]):
            _bpp, w, h, clut, p, n = tim_parts(blob, 0)
            pal = np.array([_rgb(c) for c in clut], np.uint8)
            idx = np.array([v for b in blob[p:p + n] for v in (b & 15, b >> 4)]).reshape(h, w)
            row.append(Image.fromarray(pal[idx]))
        pairs.append(row)
    cols = 8
    sheet = Image.new("RGB", (cols * 132, -(-len(pairs) // cols) * 66), (60, 0, 60))
    for k, (a, b) in enumerate(pairs):
        x, y = (k % cols) * 132, (k // cols) * 66
        sheet.paste(a, (x, y))
        sheet.paste(b, (x + 64, y))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(d / "compare.png")
    print(f"seals: {len(pairs)} images -> {d}")


def check():
    tree = ROOT / "work/disc1/tree"
    errs = []
    for rel, new in patches(1, tree).items():
        if rel.endswith(".CHM"):     # the EXE's loading pixels are span-checked by build.verify_bins
            errs += verify(rel, (tree / rel).read_bytes(), new)
        if rel.endswith(".LZD"):
            errs += verify_tim_lzd(rel, (tree / rel).read_bytes(), new)
        if rel in vlz_files():
            errs += verify_vlz(rel, (tree / rel).read_bytes(), new)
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
        preview(a.groups or list(GROUPS) + ["seals", "staff", "vlz"])
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())
