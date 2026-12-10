"""jpleft.py: leftover Japanese in the built EXE and overlays ($SKILL/scripts/jp_left.py --sjis --orig), each run
mapped to the script/bin entry that holds it and why it is still Japanese.

    python -X utf8 tools/jpleft.py [--disc N ..] [--tsv work/qa/jp_left.tsv]

Needs a normal build (build/stage/discN/). For each EXE/overlay (TCCMN decompressed) jp_left reports the runs whose
bytes are unchanged from the disc; each is classified:
  unused / tty / debug / nontext   the entry is in script/bin but never drawn (status or docs/bin_groups.tsv)
  pinned-tail                      a tail the linker shared, inside a string that was relocated (old copy, no
                                   pointer left; insert.bin_patches keeps the parent's bytes when a tail has no text)
  known                            listed in docs/jp_known.tsv (file, hex offset, reason)
  UNTRANSLATED                     a drawn entry with no English
  NOT EXTRACTED                    no script/bin entry covers it: an extractor blind spot until shown otherwise
Exit 1 while any run is UNTRANSLATED or NOT EXTRACTED and not in docs/jp_known.tsv.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import insert  # noqa: E402
import lzd  # noqa: E402
from skill import SKILL  # noqa: E402

KNOWN = ROOT / "docs/jp_known.tsv"
RUN = re.compile(r"^0x([0-9A-Fa-f]+)\s+(\d+)B\s+(.*)$")


def known():
    out = {}
    if KNOWN.exists():
        for line in KNOWN.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                c = line.split("\t")
                out[(c[0], int(c[1], 16))] = c[2] if len(c) > 2 else ""
    return out


def runs(built, orig):
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/jp_left.py"), str(built),
                        "--orig", str(orig), "--sjis", "--limit", "1000000"], capture_output=True, text=True,
                       encoding="utf-8")
    return [(int(m[1], 16), int(m[2]), m[3]) for m in map(RUN.match, r.stdout.splitlines()) if m]


def classify(name, doc, off, n):
    base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
    a = off - foff + base
    for e in doc["lines"]:
        s = int(e["id"].split("@")[1], 16)
        if s <= a < s + max(e.get("max", 0), len(insert.codec.sjis_encode(e["jp"])) + 1) or a <= s < a + n:
            groups = batches.GROUPS.get(e["id"], [])
            if e.get("status") == "unused":
                return e["id"], "unused"
            if groups and all(g in batches.NOT_DRAWN for g in groups):
                return e["id"], "/".join(groups)
            if not groups or e.get("kind") == "printf":
                return e["id"], "nontext" if not groups else "tty"
            if not e.get("en"):
                return e["id"], "UNTRANSLATED"
            return e["id"], "pinned-tail" if s != a else "translated, bytes kept (check)"
    return "", "NOT EXTRACTED"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--disc", type=int, action="append", choices=(1, 2, 3))
    ap.add_argument("--tsv", default=str(ROOT / "work/qa/jp_left.tsv"))
    a = ap.parse_args()
    docs, keep, rows = dict(insert.bin_docs()), known(), []
    tmp = Path(tempfile.mkdtemp())
    for disc in a.disc or (1, 2, 3):
        tree, stage = ROOT / f"work/build/disc{disc}/tree", ROOT / f"build/stage/disc{disc}"
        for name in insert.BIN_ORDER:
            rel = insert.EXE_NAME[disc] if name == "EXE" else insert.BIN_FILES[name]
            built, orig = stage / rel, tree / rel
            if not built.is_file():
                continue
            if name in insert.LZD_BINS:
                for p, src in (("b", built), ("o", orig)):
                    (tmp / f"{name}.{p}").write_bytes(lzd.decompress(src.read_bytes())[0])
                built, orig = tmp / f"{name}.b", tmp / f"{name}.o"
            for off, n, text in runs(built, orig):
                eid, why = classify(name, docs[name], off, n)
                if (name, off) in keep:
                    why = "known: " + keep[(name, off)]
                rows.append((disc, name, f"{off:06X}", str(n), eid, why, text))
    out = Path(a.tsv)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8")
    tally = {}
    for r in rows:
        tally[r[5].split(":")[0]] = tally.get(r[5].split(":")[0], 0) + 1
    print(f"{out}: {len(rows)} runs; " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items())))
    bad = [r for r in rows if r[5] in ("UNTRANSLATED", "NOT EXTRACTED", "translated, bytes kept (check)")]
    for r in bad[:60]:
        print("\t".join(map(str, r)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
