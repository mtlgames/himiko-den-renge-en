"""fmv.py: English credits burned into the opening movie MOVIE/HMM_20.STR (disc 1), gfx/fmv.tsv.

    python -X utf8 tools/fmv.py scan X,Y,W,H FIRST LAST [--keep R;R]  # per frame: text pixels, bbox
    python -X utf8 tools/fmv.py preview [CARD..] [--every N]  # work/fmv/preview/<card>/fNNNN.png (orig | new)
    python -X utf8 tools/fmv.py build                        # rebuild work/fmv/cache/<key>.STR, verify, print path

How (docs/re/graphics.md §Opening movie credits): jPSXdec exports every video frame of the original file once
(work/fmv/src/frames). Each card row of gfx/fmv.tsv covers a frame range. In every frame of it the text mask is
the white top-hat (bright detail narrower than 9 px) that is near-neutral (the text is white, the forest green),
inside the card's search rect and outside its keep rects (the 火魅子伝 logo stays, D5), plus the faint strokes of
a fade next to it, grown 2 px; that is inpainted (OpenCV TELEA) and the English drawn white with a soft shadow.
Fade: the card's text strength in this frame over its 90th percentile. Position: static cards (move s) centre
the English on the Japanese text's box; drifting ones (move d) follow a straight-line fit of the text centroid,
shifted as a whole to stay inside the card's `area` (so it never crosses the logo). Cards may overlap in frames
(cross-fades): later rows draw over earlier ones.
jPSXdec re-encodes those frames into a copy of the original (`-replaceframes`); verify() then holds the result
to: same size, every non-video sector byte-identical, video sectors changed only in replaced frames.

Needs OpenCV, Java 17 (~/.jdks) and jPSXdec v2.0 (tools/jpsxdec/, docs/re/graphics.md) only when the cache key
changes: the key hashes the original file, gfx/fmv.tsv, this script and the font, so a checkout with a filled
work/fmv/cache builds without them.
"""
import argparse
import csv
import glob
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REL = "MOVIE/HMM_20.STR"
TSV = ROOT / "gfx/fmv.tsv"
WORK = ROOT / "work/fmv"
FONT = ROOT / "fonts/PT_Sans-Web-Bold.ttf"
NARROW = ROOT / "fonts/PT_Sans-Narrow-Web-Bold.ttf"
JPSXDEC = ROOT / "tools/jpsxdec/jpsxdec_v2.0/jpsxdec.jar"
SECT = 2336          # dumpsxiso's "mixed" sectors: 8-byte subheader + 2328 bytes
W, H = 320, 160
NFRAMES = 1365


def java():
    for p in sorted(glob.glob(str(Path.home() / ".jdks/*17*/bin/java.exe"))) + [shutil.which("java") or ""]:
        if p and Path(p).is_file():
            return p
    sys.exit("fmv: no Java (want a JDK 17 under ~/.jdks or java on PATH)")


def jpsxdec(*args, cwd):
    r = subprocess.run([java(), "-jar", str(JPSXDEC), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"fmv: jPSXdec {args} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r.stdout


def orig_path():
    sys.path.insert(0, str(ROOT))
    import build
    return build.unpack(1) / "tree" / REL


def frames_dir():
    """Every video frame of the original, exported once."""
    src = WORK / "src"
    out = src / "frames"
    if len(list(out.glob("*.png"))) < NFRAMES:
        src.mkdir(parents=True, exist_ok=True)
        jpsxdec("-f", orig_path(), "-x", "h.idx", cwd=src)
        jpsxdec("-x", "h.idx", "-i", "0", "-vf", "png", "-noaud", "-dir", "frames", cwd=src)
    return out


_cache = {}


def load(i):
    import numpy as np
    from PIL import Image
    if i not in _cache:
        if len(_cache) > 400:
            _cache.clear()
        _cache[i] = np.asarray(Image.open(frames_dir() / f"HMM_20.STR[0][{i:04d}].png").convert("RGB"))
    return _cache[i]


# ---- cards ----

def rect(s):
    return tuple(int(v) for v in s.split(",")) if s else None


def cards():
    """Rows of gfx/fmv.tsv: card, first, last (jPSXdec frame indices), rect (search), keep (';'-separated rects
    never touched), area (where the English may sit), move (s|d), size (font px), font (b = PT Sans Bold,
    n = PT Sans Narrow Bold), en (lines split by '|'; 'A~B'
    sets B in a second column after the widest A; an empty line is a gap)."""
    rows = []
    with open(TSV, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["card"].startswith("#"):
                continue
            r["first"], r["last"], r["size"] = int(r["first"]), int(r["last"]), int(r["size"])
            r["rect"], r["area"] = rect(r["rect"]), rect(r["area"]) or rect(r["rect"])
            r["keep"] = [rect(k) for k in r["keep"].split(";") if k]
            r["thr"] = 28
            r["font"] = NARROW if r["font"] == "n" else FONT
            rows.append(r)
    return rows


def text_mask(img, card, thr=None, faint=False):
    """(bool mask of credit-text pixels in this frame, top-hat image). faint: the dim strokes of a fade (lower
    brightness floor; only kept next to a strong mask)."""
    import cv2
    import numpy as np
    thr = card["thr"] if thr is None else thr
    g = img.max(2).astype(np.int16)
    sat = g - img.min(2)
    th = cv2.morphologyEx(img.max(2), cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8)).astype(np.int16)
    m = (th > thr) & (sat < (40 if faint else 32)) & (g > (40 if faint else 110))
    region = np.zeros_like(m)
    x, y, w, h = card["rect"]
    region[y:y + h, x:x + w] = True
    if card["keep"]:
        region &= ~logo_mask(card)
    return m & region, th


LOGO_REF = 8  # a frame with the 火魅子伝 logo alone on black
FLOOR = 6     # mean top-hat of the background under the text's shape with no text there


def logo_mask(card):
    """Pixels never touched: inside the card's keep rects, those lit in frame LOGO_REF (the logo), grown 1 px.
    Japanese strokes crossing the logo stay there for the few frames they do."""
    import cv2
    import numpy as np
    lit = cv2.dilate((load(LOGO_REF).max(2) > 50).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    keep = np.zeros((H, W), bool)
    for kx, ky, kw, kh in card["keep"]:
        keep[ky:ky + kh, kx:kx + kw] = True
    return lit & keep


def shift(m, dx):
    """Bool mask moved dx pixels right (left if negative), vacated columns False."""
    import numpy as np
    out = np.roll(m, dx, axis=1)
    if dx > 0:
        out[:, :dx] = False
    elif dx < 0:
        out[:, dx:] = False
    return out


class Track:
    """A card's text over its frames: per-frame mask and strength, the drift fit x = a*frame + b, the Japanese
    text box (drift removed) and the English placement shift that keeps it inside the card's area."""

    def __init__(self, card):
        import numpy as np
        self.card = card
        self.mask, self.th = {}, {}
        for i in range(card["first"], card["last"] + 1):
            self.mask[i], self.th[i] = text_mask(load(i), card)
        raw = {i: float(self.th[i][m].sum()) for i, m in self.mask.items()}
        peak = np.percentile(list(raw.values()), 90) or 1.0
        solid = [i for i in raw if raw[i] >= 0.6 * peak and self.mask[i].sum() > 20]
        if not solid:
            sys.exit(f"fmv: card {card['card']}: no text found in its frames")
        self.solid = solid
        cx = [np.nonzero(self.mask[i])[1].mean() for i in solid]
        if card["move"] == "d":
            self.a, self.b = (float(v) for v in np.polyfit(solid, cx, 1))
        else:
            self.a, self.b = 0.0, float(np.median(cx))
        boxes = []
        for i in solid:
            yy, xx = np.nonzero(self.mask[i])
            off = self.a * i
            boxes.append((xx.min() - off, yy.min(), xx.max() - off, yy.max()))
        self.box = tuple(float(np.median([b[k] for b in boxes])) for k in range(4))
        # where the text is in every frame: a static card's union of solid masks; a drifting card's nearest solid
        # mask moved by the drift (a fade's dim strokes are too faint to find alone against the bark)
        self.pred = {}
        key = np.logical_or.reduce([self.mask[i] for i in solid])
        # dim strokes (brackets, the thin ー of vertical text) that stay with the text through the solid frames,
        # found in drift-compensated coordinates (frame r)
        import cv2
        r = solid[len(solid) // 2]
        at_r = lambda m, i: shift(m, int(round(self.a * (r - i))))  # noqa: E731
        dim = np.mean([at_r(text_mask(load(i), card, thr=14, faint=True)[0], i) for i in solid], axis=0) >= 0.7
        strong = np.logical_or.reduce([at_r(self.mask[i], i) for i in solid])
        dim &= cv2.dilate(strong.astype(np.uint8), np.ones((11, 11), np.uint8)) > 0
        if card["move"] == "s":
            key |= dim
        for i in self.mask:
            if card["move"] == "s":
                self.pred[i] = key
                continue
            j = min(solid, key=lambda s: abs(s - i))
            self.pred[i] = shift(self.mask[j], int(round(self.a * (i - j)))) | shift(dim, int(round(self.a * (i - r))))
        # fade: mean top-hat over the predicted text, against the solid frames' own (minus a dark-background floor)
        ref = float(np.median([self.th[i][self.pred[i]].clip(0).mean() for i in solid]))
        self.alpha = {}
        for i, p in self.pred.items():
            v = float(self.th[i][p].clip(0).mean()) if p.any() else 0.0
            self.alpha[i] = min(1.0, max(0.0, (v - FLOOR) / (ref - FLOOR)))
        self.let = lettering(card)
        # English placement: centred on the box, drifting with it, then one shift for the whole card into area
        lw, lh = self.let.size
        x0, y0, x1, y1 = self.box
        self.x = {i: (x0 + x1) / 2 + self.a * i - lw / 2 for i in self.mask}
        y = (y0 + y1) / 2 - lh / 2
        ax, ay, aw, ah = card["area"]
        lo, hi = min(self.x.values()), max(self.x.values())
        nudge = max(0.0, ax - lo) - max(0.0, hi - (ax + aw - lw))
        self.x = {i: min(max(x + nudge, ax), ax + aw - lw) for i, x in self.x.items()}
        self.y = min(max(y, ay), ay + ah - lh)

    def apply(self, img, i):
        """img (the frame so far, RGB uint8) with this card's text inpainted and its English drawn."""
        import cv2
        import numpy as np
        # this frame's strong mask, the predicted text, and dim pixels next to them
        pred = self.pred[i].astype(np.uint8)
        if self.card["move"] == "d":  # the fit is a line; the drift is not quite
            pred = cv2.dilate(pred, np.ones((3, 3), np.uint8))
        base = (self.mask[i] | pred.astype(bool)).astype(np.uint8)
        f2, _ = text_mask(load(i), self.card, thr=14, faint=True)
        near = cv2.dilate(base, np.ones((3, 3), np.uint8)) > 0
        mask = cv2.dilate((base.astype(bool) | (f2 & near)).astype(np.uint8), np.ones((5, 5), np.uint8))
        lm = logo_mask(self.card)
        mask[lm] = 0
        out = img
        if lm.any():  # the logo from the clean frame: text crossing it would bleed into the fill
            out = img.copy()
            out[lm] = load(LOGO_REF)[lm]
            img = out
        if mask.any():
            out = cv2.inpaint(np.ascontiguousarray(img[..., ::-1]), mask, 3, cv2.INPAINT_TELEA)[..., ::-1]
        alpha = self.alpha[i]
        if alpha <= 0.02:
            return np.ascontiguousarray(out)
        let = np.asarray(self.let, dtype=float) / 255.0
        lh, lw = let.shape
        x, yi = self.x[i], int(round(self.y))
        xb, fx = int(np.floor(x)), x - np.floor(x)
        cov = np.zeros((H, W))
        for sx, wgt in ((0, 1 - fx), (1, fx)):  # sub-pixel drift: blend the two integer placements
            xs = xb + sx
            x0, x1, y0, y1 = max(0, xs), min(W, xs + lw), max(0, yi), min(H, yi + lh)
            if x1 > x0 and y1 > y0:
                cov[y0:y1, x0:x1] += wgt * let[y0 - yi:y1 - yi, x0 - xs:x1 - xs]
        cov *= alpha
        shadow = np.zeros_like(cov)  # soft drop shadow down and right, so text holds over bright leaves
        shadow[1:, 1:] = cov[:-1, :-1]
        shadow[1:, :] = np.maximum(shadow[1:, :], cov[:-1, :] * 0.7)
        shadow[:, 1:] = np.maximum(shadow[:, 1:], cov[:, :-1] * 0.7)
        o = out.astype(float) * (1 - 0.6 * shadow[..., None])
        o = o * (1 - cov[..., None]) + 235 * cov[..., None]
        return np.clip(o, 0, 255).astype(np.uint8)


def lettering(card):
    """White coverage image (PIL 'L') of the card's English lines, cropped to the ink."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(card["font"]), card["size"])
    lines = card["en"].split("|")
    asc, desc = f.getmetrics()
    lh = asc + desc - 2
    col = max((f.getlength(t.split("~")[0]) for t in lines if "~" in t), default=0) + card["size"]
    widths = [col + f.getlength(t.split("~")[1]) if "~" in t else f.getlength(t) for t in lines]
    w = int(max(widths)) + 4
    im = Image.new("L", (w, lh * len(lines) + 4), 0)
    dr = ImageDraw.Draw(im)
    for n, t in enumerate(lines):
        if "~" in t:
            a, b = t.split("~")
            dr.text((1, n * lh), a, font=f, fill=255)
            dr.text((1 + col, n * lh), b, font=f, fill=255)
        else:
            dr.text(((w - f.getlength(t)) / 2, n * lh), t, font=f, fill=255)
    return im.crop(im.getbbox())


def render(card_rows, outdir=None, only=None):
    """{frame: new RGB array} for every frame some card covers (cards applied in row order); with outdir, also
    written there as fNNNN.png."""
    from PIL import Image
    frames = {}
    for c in card_rows:
        t = Track(c)
        for i in range(c["first"], c["last"] + 1):
            if only is None or i in only:
                frames[i] = t.apply(frames.get(i, load(i)), i)
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)
        for i, a in frames.items():
            Image.fromarray(a).save(outdir / f"f{i:04d}.png")
    return frames


# ---- build + verify ----

def key(orig):
    h = hashlib.sha1(orig)
    for p in (TSV, Path(__file__), FONT, NARROW):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def build(orig):
    """The re-lettered HMM_20.STR for the original bytes `orig` (cached under work/fmv/cache)."""
    k = key(orig)
    cached = WORK / "cache" / f"{k}.STR"
    if cached.is_file():
        return cached.read_bytes()
    job = WORK / "job"
    if job.exists():
        shutil.rmtree(job)
    job.mkdir(parents=True)
    frames = sorted(render(cards(), job))
    xml = ['<?xml version="1.0"?>', '<str-replace version="0.3">']
    xml += [f'  <replace frame="{i}">f{i:04d}.png</replace>' for i in frames]
    xml.append("</str-replace>")
    (job / "r.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    (job / "HMM_20.STR").write_bytes(orig)
    jpsxdec("-f", "HMM_20.STR", "-x", "h.idx", cwd=job)
    log = jpsxdec("-x", "h.idx", "-i", "0", "-replaceframes", "r.xml", cwd=job)
    (job / "replace.log").write_text(log, encoding="utf-8")
    new = (job / "HMM_20.STR").read_bytes()
    errs = verify(orig, new, set(frames))
    if errs:
        sys.exit("fmv: " + "\n  ".join(errs[:20]))
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(new)
    cached.with_suffix(".frames").write_text(" ".join(map(str, frames)), encoding="utf-8")
    return new


def video_frame(sec):
    """STR frame number of a 2336-byte sector if it is an MDEC video chunk (STR magic 0x0160 0x8001 after the
    8-byte subheader), else None."""
    d = sec[8:]
    if d[0:4] == b"\x60\x01\x01\x80":
        return int.from_bytes(d[8:12], "little")
    return None


def verify(orig, new, frames=None):
    """[] if new differs from orig only in video sectors of the replaced frames (jPSXdec indices; None = the
    cached run's list): same size, every audio/other sector byte-identical."""
    if len(orig) != len(new):
        return [f"{REL}: size {len(new)} != original {len(orig)}"]
    if len(orig) % SECT:
        return [f"{REL}: size not a multiple of {SECT}"]
    if frames is None:
        lst = WORK / "cache" / f"{key(orig)}.frames"
        frames = {int(v) for v in lst.read_text().split()} if lst.is_file() else set()
    errs, base = [], None
    for n in range(len(orig) // SECT):
        a, b = orig[n * SECT:(n + 1) * SECT], new[n * SECT:(n + 1) * SECT]
        fa = video_frame(a)
        if base is None and fa is not None:
            base = fa  # STR numbering of jPSXdec frame 0
        if a == b:
            continue
        if fa is None or video_frame(b) != fa:
            errs.append(f"{REL}: sector {n} changed and is not the same frame's video chunk")
        elif fa - base not in frames:
            errs.append(f"{REL}: sector {n} (frame {fa - base}) changed but that frame was not replaced")
    return errs


# ---- CLI ----

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("rect")
    s.add_argument("first", type=int)
    s.add_argument("last", type=int)
    s.add_argument("--keep", default="")
    p = sub.add_parser("preview")
    p.add_argument("cards", nargs="*")
    p.add_argument("--every", type=int, default=6)
    sub.add_parser("build")
    a = ap.parse_args()
    if a.cmd == "scan":
        import numpy as np
        c = {"rect": rect(a.rect), "keep": [rect(k) for k in a.keep.split(";") if k], "thr": 28}
        for i in range(a.first, a.last + 1):
            m, th = text_mask(load(i), c)
            yy, xx = np.nonzero(m)
            print(i, len(xx), *(("x", xx.min(), xx.max(), "y", yy.min(), yy.max(), "cx", int(xx.mean()),
                                 "s", int(th[m].sum())) if len(xx) else ("-",)))
    elif a.cmd == "preview":
        import numpy as np
        from PIL import Image
        rows = cards()
        for c in rows:
            if a.cards and c["card"] not in a.cards:
                continue
            want = set(range(c["first"], c["last"] + 1, a.every))
            frames = render([r for r in rows if r["first"] <= c["last"] and r["last"] >= c["first"]], only=want)
            d = WORK / "preview" / c["card"]
            if d.exists():
                shutil.rmtree(d)
            d.mkdir(parents=True)
            for i in sorted(want):
                Image.fromarray(np.concatenate([load(i), frames[i]], 1)).save(d / f"f{i:04d}.png")
            print(c["card"], d)
    else:
        orig = orig_path().read_bytes()
        new = build(orig)
        print(WORK / "cache" / f"{key(orig)}.STR", "changed sectors:",
              sum(orig[n:n + SECT] != new[n:n + SECT] for n in range(0, len(orig), SECT)))


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
