"""fmvsub.py: English subtitles burned into the spoken movies (MOVIE/HMM_*.STR), from gfx/fmv_subs.tsv.

    python -X utf8 tools/fmvsub.py preview [MOVIE..]   # work/fmv/subs/preview/<movie>.png: one frame per line
    python -X utf8 tools/fmvsub.py build [MOVIE..]     # rebuild work/fmv/cache/<movie>_<key>.STR, verify
    python -X utf8 tools/fmvsub.py frames MOVIE        # every frame of the original, for timing checks

How (docs/re/graphics.md §Movie subtitles): every movie is 320x160 MDEC at 15 fps (all intra frames). jPSXdec
exports the original's frames once (work/fmv/src/<movie>/); each tsv row covers frames round(start*15) ..
round(end*15) + HOLD, at least MIN_FRAMES long and cut 2 frames short of the next row. The English is drawn
on those frames, centred near the bottom edge: PT Sans Bold, white, a 2 px black outline and a soft shadow, no
box (D31). Lines wrap to WRAP px, balanced over two lines. jPSXdec `-replaceframes` re-encodes them into a copy
of the original (full-frame replace: `partial-replace` smears the edges of new text). verify() holds the result
to: same size, every non-video sector byte-identical, video sectors changed only in the replaced frames.

Needs Java 17 and jPSXdec v2.0 (as tools/fmv.py) only when a movie's cache key changes: the key hashes the
original file, that movie's tsv rows, this script and the font.
"""
import argparse
import csv
import hashlib
import math
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fmv  # noqa: E402 (jPSXdec runner, sector layout)

ROOT = fmv.ROOT
TSV = ROOT / "gfx/fmv_subs.tsv"
WORK = ROOT / "work/fmv"
FONT = ROOT / "fonts/PT_Sans-Web-Bold.ttf"
FPS = 15
W, H = 320, 160
SIZE = 14           # font px
STROKE = 2          # outline px
WRAP = 300          # widest line, px
BOTTOM = 5          # px from the frame's bottom edge to the last line's baseline area
HOLD = 4            # frames the line stays up after the voice stops
MIN_FRAMES = 18     # 1.2 s on screen at least
GAP = 2             # frames between two lines


def rows():
    """{movie: [row]} from gfx/fmv_subs.tsv; row = {start, end, speaker, jp, en}, sorted by start."""
    out = {}
    with open(TSV, encoding="utf-8", newline="") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    for r in csv.DictReader(lines, delimiter="\t"):
        r["start"], r["end"] = float(r["start"]), float(r["end"])
        out.setdefault(r["movie"], []).append(r)
    for v in out.values():
        v.sort(key=lambda r: r["start"])
    return out


def rel(movie):
    return f"MOVIE/{movie}.STR"


def spans(movie_rows, nframes):
    """[(first, last, row)] in jPSXdec frame indices."""
    out = []
    for n, r in enumerate(movie_rows):
        a = round(r["start"] * FPS)
        b = max(round(r["end"] * FPS) + HOLD, a + MIN_FRAMES - 1)
        if n + 1 < len(movie_rows):
            b = min(b, round(movie_rows[n + 1]["start"] * FPS) - GAP)
        out.append((a, min(b, nframes - 1), r))
    return out


# ---- source frames ----

def orig_path(movie):
    """The original file from the first disc that has it."""
    sys.path.insert(0, str(ROOT))
    import build
    for disc in (1, 2, 3):
        p = build.unpack(disc) / "tree" / rel(movie)
        if p.is_file():
            return p
    sys.exit(f"fmvsub: {rel(movie)} is on no disc")


def frames_dir(movie, orig=None):
    """Every video frame of the original, exported once: work/fmv/src/<movie>/frames/<movie>.STR[0][NNNN].png."""
    src = WORK / "src" / movie
    out = src / "frames"
    done = src / "count.txt"
    if not done.is_file() or len(list(out.glob("*.png"))) != int(done.read_text()):
        if src.exists():
            shutil.rmtree(src)
        src.mkdir(parents=True)
        p = src / f"{movie}.STR"
        if orig is None:
            shutil.copy(orig_path(movie), p)
        else:
            p.write_bytes(orig)
        fmv.jpsxdec("-f", p.name, "-x", "h.idx", cwd=src)
        fmv.jpsxdec("-x", "h.idx", "-i", "0", "-vf", "png", "-noaud", "-dir", "frames", cwd=src)
        p.unlink()
        done.write_text(str(len(list(out.glob("*.png")))))
    return out


def frame(movie, i):
    from PIL import Image
    return Image.open(frames_dir(movie) / f"{movie}.STR[0][{i:04d}].png").convert("RGB")


def nframes(movie):
    return int((WORK / "src" / movie / "count.txt").read_text()) if (WORK / "src" / movie / "count.txt").is_file() \
        else len(list(frames_dir(movie).glob("*.png")))


# ---- lettering ----

def wrap(text, font):
    """Lines of text: '|' breaks, else one line if it fits WRAP, else the most balanced 2-line split."""
    if "|" in text:
        return text.split("|")
    if font.getlength(text) <= WRAP:
        return [text]
    words = text.split(" ")
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wa, wb = font.getlength(a), font.getlength(b)
        if max(wa, wb) <= WRAP and (best is None or max(wa, wb) < best[0]):
            best = (max(wa, wb), [a, b])
    if best is None:
        sys.exit(f"fmvsub: does not fit 2 lines of {WRAP} px: {text}")
    return best[1]


def overlay(text):
    """RGBA 320x160 layer with the subtitle (outline, shadow, white fill)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    f = ImageFont.truetype(str(FONT), SIZE)
    lines = wrap(text, f)
    asc, desc = f.getmetrics()
    lh = asc + desc - 1
    y0 = H - BOTTOM - lh * len(lines) - desc // 2 + 1
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(fill), ImageDraw.Draw(shadow)
    for n, t in enumerate(lines):
        x, y = round((W - f.getlength(t)) / 2), y0 + n * lh
        ds.text((x + 1, y + 1), t, font=f, fill=(0, 0, 0, 200), stroke_width=STROKE, stroke_fill=(0, 0, 0, 200))
        d.text((x, y), t, font=f, fill=(255, 255, 255, 255), stroke_width=STROKE, stroke_fill=(0, 0, 0, 255))
    return Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(1)), fill)


def render(movie, movie_rows, outdir=None):
    """{frame index: subtitled PIL image} for every frame a row covers; with outdir also saved as fNNNN.png."""
    from PIL import Image
    out = {}
    for a, b, r in spans(movie_rows, nframes(movie)):
        layer = overlay(r["en"])
        for i in range(a, b + 1):
            out[i] = Image.alpha_composite(frame(movie, i).convert("RGBA"), layer).convert("RGB")
            if outdir:
                out[i].save(outdir / f"f{i:04d}.png")
    return out


# ---- build + verify ----

def key(movie, orig, movie_rows):
    h = hashlib.sha1(orig)
    h.update(repr([(r["start"], r["end"], r["en"]) for r in movie_rows]).encode())
    for p in (Path(__file__), FONT):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def build(movie, orig):
    """The subtitled STR for the original bytes `orig` (cached under work/fmv/cache)."""
    mrows = rows()[movie]
    cached = WORK / "cache" / f"{movie}_{key(movie, orig, mrows)}.STR"
    if cached.is_file():
        return cached.read_bytes()
    frames_dir(movie, orig)
    job = WORK / "job_sub" / movie
    if job.exists():
        shutil.rmtree(job)
    job.mkdir(parents=True)
    frames = sorted(render(movie, mrows, job))
    xml = ['<?xml version="1.0"?>', '<str-replace version="0.3">']
    xml += [f'  <replace frame="{i}">f{i:04d}.png</replace>' for i in frames]
    xml.append("</str-replace>")
    (job / "r.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    (job / f"{movie}.STR").write_bytes(orig)
    fmv.jpsxdec("-f", f"{movie}.STR", "-x", "h.idx", cwd=job)
    log = fmv.jpsxdec("-x", "h.idx", "-i", "0", "-replaceframes", "r.xml", cwd=job)
    (job / "replace.log").write_text(log, encoding="utf-8")
    new = (job / f"{movie}.STR").read_bytes()
    errs = verify(movie, orig, new, set(frames))
    if errs:
        sys.exit("fmvsub: " + "\n  ".join(errs[:20]))
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(new)
    cached.with_suffix(".frames").write_text(" ".join(map(str, frames)), encoding="utf-8")
    return new


def verify(movie, orig, new, frames=None):
    """[] if new differs from orig only in video sectors of the replaced frames (None = the cached run's list):
    same size, every audio/other sector byte-identical."""
    name, sect = rel(movie), fmv.SECT
    if len(orig) != len(new):
        return [f"{name}: size {len(new)} != original {len(orig)}"]
    if len(orig) % sect:
        return [f"{name}: size not a multiple of {sect}"]
    if frames is None:
        lst = WORK / "cache" / f"{movie}_{key(movie, orig, rows()[movie])}.frames"
        if not lst.is_file():
            return [f"{name}: no cached frame list {lst.name} (run tools/fmvsub.py build)"]
        frames = {int(v) for v in lst.read_text().split()}
    errs, base = [], None
    for n in range(len(orig) // sect):
        a, b = orig[n * sect:(n + 1) * sect], new[n * sect:(n + 1) * sect]
        fa = fmv.video_frame(a)
        if base is None and fa is not None:
            base = fa
        if a == b:
            continue
        if fa is None or fmv.video_frame(b) != fa:
            errs.append(f"{name}: sector {n} changed and is not the same frame's video chunk")
        elif fa - base not in frames:
            errs.append(f"{name}: sector {n} (frame {fa - base}) changed but that frame was not replaced")
    return errs


def patches(tree):
    """{rel: new bytes} for every subtitled movie present in this disc's tree."""
    return {rel(m): build(m, (tree / rel(m)).read_bytes()) for m in rows() if (tree / rel(m)).is_file()}


def is_subbed(path):
    return any(path == rel(m) for m in rows())


# ---- CLI ----

def preview(movie):
    """One sheet per movie: each line's middle frame, 2x, with its time and speaker."""
    from PIL import Image, ImageDraw
    mrows = rows()[movie]
    sp = spans(mrows, nframes(movie))
    cols, scale = 2, 2
    tw, th = W * scale, H * scale + 14
    sheet = Image.new("RGB", (cols * tw, math.ceil(len(sp) / cols) * th), (24, 24, 24))
    dr = ImageDraw.Draw(sheet)
    for k, (a, b, r) in enumerate(sp):
        i = (a + b) // 2
        im = Image.alpha_composite(frame(movie, i).convert("RGBA"), overlay(r["en"])).convert("RGB")
        x, y = (k % cols) * tw, (k // cols) * th
        dr.text((x + 4, y + 1), f"{movie} f{a}-{b} ({a / FPS:.1f}s) {r['speaker']}", fill=(255, 220, 0))
        sheet.paste(im.resize((tw, H * scale), Image.NEAREST), (x, y + 14))
    out = WORK / "subs" / "preview" / f"{movie}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("preview", "build", "frames"))
    ap.add_argument("movies", nargs="*")
    a = ap.parse_args()
    movies = a.movies or sorted(rows())
    for m in movies:
        if a.cmd == "frames":
            print(frames_dir(m))
        elif a.cmd == "preview":
            print(preview(m))
        else:
            orig = orig_path(m).read_bytes()
            new = build(m, orig)
            print(m, "changed sectors:", sum(orig[n:n + fmv.SECT] != new[n:n + fmv.SECT]
                                             for n in range(0, len(orig), fmv.SECT)))


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
