"""Review input: JP/EN pairs for reviewers (docs/reviewer-brief.md).

    python -X utf8 tools/pairs.py batch b001 b002 ... --out work/qa/review/r001.txt

Each batch row becomes `>> id | speaker | JP` / `   EN` (the English as stored, boxes split by `{wait}`, rows by
` / `), with the batch's own neighbours as context. Reads the .out.tsv when the batch is not merged yet.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402


def show(s):
    return s.replace("\n", " / ")


def batch_pairs(names):
    entries = batches.index()
    out = []
    for b in names:
        rows = batches.read_tsv(batches.TL / f"{b}.tsv")
        done = {}
        p = batches.TL / f"{b}.out.tsv"
        if p.exists():
            done = {r[0]: batches.to_stored(entries[r[0]], "\t".join(r[1:])) for r in batches.read_tsv(p)
                    if r[0] in entries}
        out.append(f"## batch {b}")
        for r in rows:
            e = entries[r[0]]
            en = e.get("en") or done.get(r[0], "")
            out.append(f">> {r[0]} | {r[1]} | {show(e['jp'])}\n   {show(en)}")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["batch"])
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(batch_pairs(a.names), encoding="utf-8")
    print(a.out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
