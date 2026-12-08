"""Per-EVE-file text counts (dialogue ops, unique strings), to size the warp scene list.

  python -X utf8 tools/debug/evestats.py [--tsv]
"""
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import eve  # noqa: E402


def main():
    seen = {}
    rows = []
    for disc in (1, 2, 3):
        for p in sorted((ROOT / f"work/disc{disc}/tree").glob("EVENT*/*.EVE")):
            key = (p.parent.name, p.name)
            if key in seen:
                continue
            seen[key] = disc
            ops = eve.parse(p.read_bytes(), eve.dialect_for(p))
            texts = [o.text[1] for o in ops if o.text]
            rows.append((disc, p.parent.name, p.stem, len(texts), len(set(texts))))
    if "--tsv" in sys.argv:
        print("disc\tfolder\teve\ttext_ops\tunique")
        for r in rows:
            print("\t".join(map(str, r)))
        return
    by = defaultdict(lambda: [0, 0, 0])
    for disc, folder, stem, n, u in rows:
        k = folder + "/" + stem.rstrip("0123456789").rstrip("_")
        by[k][0] += 1
        by[k][1] += n
        by[k][2] += u
    for k, (files, n, u) in sorted(by.items()):
        print(f"{k:22} files {files:3}  text ops {n:6}  unique {u:6}")


if __name__ == "__main__":
    main()
