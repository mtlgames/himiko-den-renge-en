"""build.py: rebuild the three discs into build/ with dumpsxiso + mkpsxiso.

    python -X utf8 build.py            # check rom.sha1, build every disc, print each track's SHA-1
    python -X utf8 build.py --disc 2   # one disc
    python -X utf8 build.py --verify   # identity build: no edits, fail unless every track is byte-identical to rom/
    python -X utf8 build.py --marker   # marker build: every event line `[id] filler`, every EXE/overlay string
                                       # `X12.abc...` in place (insert.bin_marker: same bytes as the Japanese)
    python -X utf8 build.py --qa 'EVENT0/A_00@0001A=text'   # override single lines (any mode but --verify)

Each disc is unpacked once (cached) into work/build/discN/ with `dumpsxiso -l -e pcm`: `-l` pins every file to its
original LBA and `-e pcm` keeps disc 1's two CD-DA tracks as raw sectors, so a repack with no edits gives back the
original image. Edited files come from patches(disc) (tools/insert.py, tools/asm/*.asm through armips): disc-relative
path -> bytes, staged under build/stage/discN/ and swapped into the layout's `source=` attribute. A file that grows
past its original sectors moves after the last file of the data track (the game opens files by name).

Output keeps the dump's file names (disc 1 split back into its three track files, plus a copy of the original cue),
so the release can make one xdelta per original .bin.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402

MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
NAME = "Himiko-den - Renge (Japan) (Disc {})"
SECTOR = 2048


def tracks(disc):
    """Original track files of a disc, in order, from its cue (rom/)."""
    cue = ROOT / "rom" / (NAME.format(disc) + ".cue")
    return [ROOT / "rom" / ln.split('"')[1] for ln in cue.read_text(encoding="utf-8").splitlines()
            if ln.startswith("FILE")]


def unpack(disc):
    """Dump disc N once into work/build/discN/ (tree/ + layout.xml); returns that dir."""
    out = ROOT / "work/build" / f"disc{disc}"
    if (out / "layout.xml").is_file():
        return out
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    cue = ROOT / "rom" / (NAME.format(disc) + ".cue")
    subprocess.run([str(MKPSXISO / "dumpsxiso.exe"), "-q", "-l", "-e", "pcm", "-x", "tree", "-s", "layout.part.xml",
                    str(cue)], cwd=out, check=True)
    (out / "layout.part.xml").rename(out / "layout.xml")
    return out


MODE = "normal"      # identity (no edits), normal (English where translated), marker (every line `[id] ...`)
OVERRIDES = {}       # --qa ID=text: single-line overrides (glyph torture, box limits)
EXE_NAME = {1: "SLPS_018.90", 2: "SLPS_018.91", 3: "SLPS_018.92"}
ARMIPS = ROOT / "tools/armips/armips.exe"


def asm(disc, tree, edited=None):
    """Assemble tools/asm/*.asm over copies of the EXE and overlays (the `edited` bytes where given, else the
    disc's); returns {disc path: bytes}."""
    edited = edited or {}
    work = ROOT / "build/asm" / f"disc{disc}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    files = {"EXE": EXE_NAME[disc], "EVENTBIN": "EVENT.BIN", "ZMAPBIN": "ZMAP.BIN"}
    args = [str(ARMIPS), str(ROOT / "tools/asm/text.asm")]
    for var, rel in files.items():
        if rel in edited:
            (work / rel).write_bytes(edited[rel])
        else:
            shutil.copyfile(tree / rel, work / rel)
        args += ["-strequ", var, str(work / rel)]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"armips failed:\n{r.stdout}{r.stderr}")
    return {rel: (work / rel).read_bytes() for rel in files.values()}


# Where tools/asm/*.asm may write, per file: (RAM start, length). RAM = file offset + base. A wrong .open header size
# once put both text readers 0x800 bytes late: the build booted, overwrote other code and kept the old readers.
ASM_BASE = {"EXE": 0x8000F800, "EVENT.BIN": 0x800911B0, "ZMAP.BIN": 0x800911B0}
ASM_RANGES = {"EXE": [(0x8002D3D0, 0xBC), (0x8002E3A8, 0xBC),
                      (0x80027234, 4), (0x80027320, 8),              # card title (docs/re/save.md)
                      (0x80026AE0, 4),                               # save list: 21-byte slot line
                      (0x8001CB00, 4), (0x8001CB6C, 4)],             # string drawer: descender drop (tools/font.py)
              "EVENT.BIN": [(0x80093640, 4), (0x8009EC1C, 8)],       # script buffer; talisman digit
              # 軍団情報 row drawer: base x, class/count columns, the jump to the wide-panel stub
              # map command ring label: x shift, scroll step/gap, other string, clip width, plate pieces
              "ZMAP.BIN": [(0x800981B4, 4), (0x80098298, 12), (0x8009834C, 4), (0x800983A4, 4), (0x80098498, 4),
                           (0x800AEAB8, 4), (0x800B07FC, 4), (0x800B08A4, 4), (0x800B08FC, 4), (0x800B0964, 4),
                           (0x800B09C8, 4), (0x800B0A10, 4), (0x800B0A34, 4), (0x800B0A70, 4), (0x800B0C28, 4),
                           # 隊長情報 level x and panel calls; 兵士情報 class/HP x and row panel calls
                           (0x800B0014, 4), (0x800B0514, 4), (0x800B055C, 4), (0x800AEED4, 4), (0x800AEF34, 4),
                           (0x800AF3A0, 4), (0x800AF3EC, 4), (0x800AF44C, 4),
                           (0x800D5800, 0x100)]}   # cap_panel/sol_panel past ZMAP's end (insert.GROW_LIMIT ZMAP)
import insert as _insert  # noqa: E402
ASM_RANGES["ZMAP.BIN"][-1:-1] = _insert.plate_spans()  # name record plate sizes (insert.zmap_plates); stub stays last


def verify_bins(disc, tree, out, logs=None):
    """romdiff every patched EXE/overlay against the original. With bin_patches' write log for a file (`logs`,
    insert.WriteLog), every string and reference word it wrote is checked (original bytes as expected, no overlap,
    not overwritten later) and the bytes it gave up must be zeros; any other changed byte outside ASM_RANGES fails.
    TCCMN (rebuilt whole) is held to insert.bin_allowed's spans. Event files (.EVE) are rebuilt whole and checked
    by eve_structure, image archives (.CHM) by gfx.verify; any other patched file with no spans or log fails."""
    import insert
    import lzd
    import romdiff
    logs = logs or {}
    spans = {rel: s for rel, s in insert.bin_allowed(disc, lambda d: tree if d == disc else unpack(d) / "tree").items()
             if rel not in logs}
    for key, ranges in ASM_RANGES.items():
        rel = EXE_NAME[disc] if key == "EXE" else key
        spans.setdefault(rel, []).extend((a - ASM_BASE[key], a - ASM_BASE[key] + n) for a, n in ranges)
    import gfx  # the loading images' pixels (tools/gfx.py, group "loading")
    spans.setdefault(EXE_NAME[disc], []).extend(gfx.loading_spans((tree / EXE_NAME[disc]).read_bytes()))
    spans.setdefault(gfx.TCCMN, []).extend(gfx.versus_spans())  # the 対 image (gfx group "versus")
    errs = []
    for rel in gfx.VLZ_EMBED & set(out):  # VLZ blocks rewritten in place inside an executable (gfx.vlz_patch)
        orig = (tree / rel).read_bytes()
        for lo, hi in gfx.vlz_spans(rel, orig):
            spans.setdefault(rel, []).append((lo, hi))
            errs += [f"disc{disc} {b}" for b in gfx.verify_vlz(f"{rel}@{lo:#x}", orig[lo:hi], out[rel][lo:hi])]
    for rel, new in sorted(out.items()):
        if rel.endswith(".EVE"):
            errs += [f"disc{disc} {rel}: {b}" for b in eve_structure(tree / rel, new)]
            continue
        if rel.endswith(".CHM"):  # image archives rebuilt by tools/gfx.py
            import gfx
            errs += [f"disc{disc} {b}" for b in gfx.verify(rel, (tree / rel).read_bytes(), new)]
            continue
        if rel == "MOVIE/HMM_20.STR":  # opening movie credits re-encoded (tools/fmv.py): video chunks of its frames
            import fmv
            errs += [f"disc{disc} {b}" for b in fmv.verify((tree / rel).read_bytes(), new)]
            continue
        import fmvsub
        if fmvsub.is_subbed(rel):  # movie subtitles re-encoded (tools/fmvsub.py): video chunks of their frames
            errs += [f"disc{disc} {b}" for b in fmvsub.verify(rel[6:-4], (tree / rel).read_bytes(), new)]
            continue
        import font
        if rel == font.REL:  # descender cells (tools/font.py): only their own bit planes
            errs += [f"disc{disc} {b}" for b in font.verify((tree / rel).read_bytes(), new)]
            continue
        if rel == gfx.STAFF_BG:  # staff-roll heading glows widened (gfx.glow_patch)
            errs += [f"disc{disc} {b}" for b in gfx.verify_glow(rel, (tree / rel).read_bytes(), new)]
            continue
        if rel in gfx.vlz_files():  # VLZ images re-lettered by gfx group "vlz"
            errs += [f"disc{disc} {b}" for b in gfx.verify_vlz(rel, (tree / rel).read_bytes(), new)]
            continue
        if rel.endswith(".LZD") and rel.split("/")[-1] in gfx.seals_rows():  # re-lettered seal TIMs (gfx "seals")
            errs += [f"disc{disc} {b}" for b in gfx.verify_tim_lzd(rel, (tree / rel).read_bytes(), new)]
            continue
        if rel not in spans and rel not in logs:
            errs.append(f"disc{disc} {rel}: patched, but no allowed spans or write log (add it to verify_bins)")
            continue
        orig = (tree / rel).read_bytes()
        if rel.endswith(".LZD"):
            orig, new = lzd.decompress(orig)[0], lzd.decompress(new)[0]
        writes = logs[rel].entries(len(new)) if rel in logs else []
        bad, _ = romdiff.check(orig, new, [range(lo, hi) for lo, hi in spans.get(rel, [])], writes)
        errs += [f"disc{disc} {rel}: {b}" for b in bad]
    if errs:
        sys.exit("romdiff: writes outside the allowed ranges:\n  " + "\n  ".join(errs[:40]))


def eve_structure(orig_path, new):
    """Re-parse a built EVE file against its original: the same op codes in order, every jump landing on the same
    op as before, every text argument a bank reference into the file. [] when it holds, else error lines."""
    import eve
    import insert
    data, dialect = orig_path.read_bytes(), eve.dialect_for(orig_path)
    ops, r, nops = eve.parse(data, dialect), eve.Reader(new, dialect=dialect), []
    try:
        for _ in ops:
            nops.append(eve.parse_op(r))
    except Exception as x:  # noqa: BLE001 (any parse failure is the finding)
        return [f"re-parse stops after {len(nops)} of {len(ops)} ops: {x}"]
    code_len, errs = r.p, []
    if [o.code for o in nops] != [o.code for o in ops]:
        errs.append("op codes differ from the original")
    old_ix = {o.off: i for i, o in enumerate(ops)} | {len(data): len(ops)}
    new_ix = {o.off: i for i, o in enumerate(nops)} | {code_len: len(nops)}
    for o, n in zip(ops, nops):
        if [old_ix.get(t) for _, t in o.jumps] != [new_ix.get(t) for _, t in n.jumps]:
            errs.append(f"op at {n.off:#x}: jumps to other ops than the original's (at {o.off:#x})")
        if n.text:
            raw = n.text[1]
            if len(raw) != 3 or raw[0] != insert.REF or not code_len <= (raw[1] | raw[2] << 8) * 2 < len(new):
                errs.append(f"op at {n.off:#x}: text argument is not a bank reference")
    return errs[:5]


def patches(disc):
    """Edited files for disc N: {path inside the disc, '/'-separated: bytes}."""
    if MODE == "identity":
        return {}
    import insert
    tree = unpack(disc) / "tree"
    tree_of = lambda d: unpack(d) / "tree"  # noqa: E731
    out, logs = insert.eve_patches(disc, tree_of, MODE, OVERRIDES), {}
    out.update(insert.bin_patches(disc, tree_of, MODE, OVERRIDES, logs=logs))
    out.update(asm(disc, tree, out))
    out["ZMAP.BIN"] = insert.zmap_plates((tree / "ZMAP.BIN").read_bytes(), out["ZMAP.BIN"])
    import gfx
    out.update(gfx.patches(disc, tree, out))
    if disc == 1:  # opening movie credits (tools/fmv.py, gfx/fmv.tsv)
        import fmv
        out[fmv.REL] = fmv.build((tree / fmv.REL).read_bytes())
    import fmvsub  # spoken movies' English subtitles (tools/fmvsub.py, gfx/fmv_subs.tsv)
    out.update(fmvsub.patches(tree))
    import font  # g j p q y redrawn with real descenders (tools/font.py; the drop is in tools/asm/text.asm)
    out[font.REL] = font.patch((tree / font.REL).read_bytes())
    verify_bins(disc, tree, out, logs)
    return out


def stage(disc, src, edits, relocate=True):
    """Write edited files under build/stage/discN/ and return a layout.xml pointing at them."""
    tree = ET.parse(src / "layout.xml")
    stage_dir = ROOT / "build/stage" / f"disc{disc}"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    left = dict(edits)
    for f in tree.iter("file"):
        rel = f.get("source", "")
        key = rel.removeprefix("tree/")
        if key not in left:
            f.set("source", str((src / rel).resolve()) if rel else rel)
            continue
        data = left.pop(key)
        orig = (src / rel).stat().st_size
        if -(-len(data) // SECTOR) > -(-orig // SECTOR):
            if not relocate:
                sys.exit(f"disc {disc}: {key} grows from {orig} to {len(data)} bytes, past its sectors "
                         "(LBA move needed)")
            # Move it after the last file, before the data track's closing dummy (the game finds files by name).
            dummy = list(tree.find(".//track[@type='data']").iter("dummy"))[-1]
            need = -(-len(data) // SECTOR)
            # The old sectors become a dummy (valid empty Form 1 sectors). Left out, mkpsxiso writes all-zero raw
            # sectors there, and the game's boot directory scan (32-sector reads from each directory's LBA) hung on
            # the bad sectors when the file sat just after the EVENT0 directory.
            hole = ET.Element("dummy", {"sectors": str(-(-orig // SECTOR)), "type": "0", "offs": f.get("offs")})
            parent = next(p for p in tree.iter() if f in list(p))
            parent.insert(list(parent).index(f) + 1, hole)
            f.set("offs", dummy.get("offs"))
            dummy.set("offs", str(int(dummy.get("offs")) + need))
        elif -(-len(data) // SECTOR) < -(-orig // SECTOR) and f.get("offs"):
            # A file that shrinks by a sector leaves its freed sectors to mkpsxiso, which writes them as all-zero
            # raw sectors: the staff roll hung reading STAFF.CHM (266 of its 267 sectors) on disc 1. Fill them
            # with a valid empty dummy, as for a moved file above.
            need = -(-len(data) // SECTOR)
            hole = ET.Element("dummy", {"sectors": str(-(-orig // SECTOR) - need), "type": "0",
                                        "offs": str(int(f.get("offs")) + need)})
            parent = next(p for p in tree.iter() if f in list(p))
            parent.insert(list(parent).index(f) + 1, hole)
        dest = stage_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        f.set("source", str(dest))
    if left:
        sys.exit(f"disc {disc}: patched files not on the disc: {sorted(left)}")
    for t in tree.iter("track"):
        if t.get("source"):
            t.set("source", str((src / t.get("source")).resolve()))
    lic = tree.find(".//license")
    lic.set("file", str((src / lic.get("file")).resolve()))
    layout = ROOT / "build" / f"disc{disc}.xml"
    layout.parent.mkdir(exist_ok=True)
    tree.write(layout, encoding="utf-8")
    return layout


def build(disc):
    """Build disc N into build/ under the original file names; returns [(track file, sha1)]."""
    src = unpack(disc)
    layout = stage(disc, src, patches(disc))
    image = ROOT / "build" / f"disc{disc}.tmp.bin"
    subprocess.run([str(MKPSXISO / "mkpsxiso.exe"), "-y", "-q", "-o", str(image), "-c", str(image.with_suffix(".cue")),
                    str(layout)], cwd=src, check=True)
    image.with_suffix(".cue").unlink()
    origs = tracks(disc)
    result = []
    # The data track (first) may grow when a file moved to its end; the CD-DA tracks after it keep their sizes.
    sizes = [o.stat().st_size for o in origs]
    sizes[0] = image.stat().st_size - sum(sizes[1:])
    with open(image, "rb") as f:
        for orig, size in zip(origs, sizes):
            data = f.read(size)
            if len(data) != size or size <= 0:
                sys.exit(f"disc {disc}: image is shorter than {orig.name}")
            (ROOT / "build" / orig.name).write_bytes(data)
            result.append((orig, hashlib.sha1(data).hexdigest()))
        if f.read(1):
            sys.exit(f"disc {disc}: image is longer than the original tracks")
    image.unlink()
    shutil.copyfile(ROOT / "rom" / (NAME.format(disc) + ".cue"), ROOT / "build" / (NAME.format(disc) + ".cue"))
    return result


def original_sha1():
    out = {}
    for ln in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#"):
            sha, name = ln.split(None, 1)
            out[Path(name.strip().lstrip("*")).name] = sha.lower()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--disc", type=int, choices=(1, 2, 3), action="append", help="disc to build (default: all)")
    ap.add_argument("--verify", action="store_true", help="identity build: fail unless every track equals the original")
    ap.add_argument("--marker", action="store_true", help="marker build: every line `[id] filler`")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT", help="override one line (\\n, {wait})")
    args = ap.parse_args()
    global MODE
    MODE = "identity" if args.verify else "marker" if args.marker else "normal"
    for q in args.qa:
        k, v = q.split("=", 1)
        OVERRIDES[k] = v.replace("\\n", "\n")
    check_rom.check()
    want = original_sha1()
    differ = []
    # build/build.sha1: every built track's SHA-1 (sha1sum format), the --build file of the visual-QA manifest
    # (qa_gate.py records one file's hash; this one changes whenever any disc does).
    stamp = ROOT / "build" / "build.sha1"
    sums = {}
    if stamp.exists():
        for ln in stamp.read_text(encoding="utf-8").splitlines():
            sha, name = ln.split("  ", 1)
            sums[name] = sha
    for disc in args.disc or (1, 2, 3):
        for orig, sha in build(disc):
            same = sha == want[orig.name]
            print(f"build/{orig.name}  {sha}  {'identical' if same else 'changed'}")
            sums[orig.name] = sha
            if not same:
                differ.append(orig.name)
    stamp.write_text("".join(f"{sums[n]}  {n}\n" for n in sorted(sums)), encoding="utf-8")
    if args.verify and differ:
        sys.exit(f"not identical: {differ}")


if __name__ == "__main__":
    main()
