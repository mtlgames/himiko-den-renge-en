"""Relocation plan of the EXE/overlay strings (tools/insert.py bin_patches) without building a disc.

    python -X utf8 tools/relocplan.py [--disc 1] [--bins EVENT,ZMAP,TACT,KAKU,EXE] [--tsv out.tsv]
Prints per binary how many strings moved and how far each grown overlay now reaches; exit 1 on the first string
that cannot be placed (the error names it). --tsv lists id -> new address.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import insert  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--disc", type=int, default=1)
    ap.add_argument("--bins")
    ap.add_argument("--tsv")
    a = ap.parse_args()
    if a.bins:
        os.environ["INSERT_BINS"] = a.bins
    tree_of = lambda d: build.unpack(d) / "tree"  # noqa: E731
    plan = {}
    try:
        out = insert.bin_patches(a.disc, tree_of, "normal", None, plan)
    except ValueError as err:
        print(f"FAIL: {err}")
        return 1
    by = {}
    for sid in plan:
        by[sid.split("@")[0]] = by.get(sid.split("@")[0], 0) + 1
    for rel, data in out.items():
        size = (tree_of(a.disc) / rel).stat().st_size
        print(f"{rel:22} {size:7} -> {len(data):7}")
    print("moved:", by)
    if a.tsv:
        Path(a.tsv).write_text("".join(f"{k}\t{v:08X}\n" for k, v in plan.items()), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
