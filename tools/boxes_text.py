"""Text by box for the width gate ($SKILL/scripts/boxes.py) and the string-read probe (tools/lua/probe_strings.lua).

    python -X utf8 tools/boxes_text.py starts            # work/qa/strings_starts.txt for probe_strings.lua
    python -X utf8 tools/boxes_text.py groups LOGDIR..   # read probe logs -> docs/bin_groups.tsv (keeps hand rows)
    python -X utf8 tools/boxes_text.py text              # work/qa/boxes_text.tsv: id, group, jp, en (every string)
    python -X utf8 tools/boxes_text.py check             # text, then boxes.py on it with docs/boxes.tsv

Groups (docs/boxes.tsv rows): event lines -> `event` (window 2, 32 cells x 3 rows, wraps by itself), choices ->
`choice`, printf -> `printf`; script/bin strings take their group from docs/bin_groups.tsv (id, group, how: the
probe's reading code `pc/ra`, or `hand` with a reason). A bin string with no row is in group `bin:unseen`, which has
no box row, so boxes.py fails until every string is seen or waived.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402

QA = ROOT / "work/qa"
GROUPS = ROOT / "docs/bin_groups.tsv"
BOXES = ROOT / "docs/boxes.tsv"


def bin_entries():
    for name, doc in insert.bin_docs():
        for e in doc["lines"]:
            if e.get("status") != "unused":
                yield name, e


def cmd_starts(_):
    addrs = sorted({int(e["id"].split("@")[1], 16) for _, e in bin_entries()})
    clusters, lo, hi = [], addrs[0], addrs[0]
    for a in addrs[1:]:
        if a - hi > 0x400:
            clusters.append((lo, hi + 1))
            lo = a
        hi = a
    clusters.append((lo, hi + 1))
    out = QA / "strings_starts.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"R {lo:08X} {hi:08X}" for lo, hi in clusters]
    lines += [" ".join(f"{a:08X}" for a in addrs[i:i + 16]) for i in range(0, len(addrs), 16)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{out}: {len(addrs)} starts in {len(clusters)} ranges")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("starts")
    a = ap.parse_args()
    {"starts": cmd_starts}[a.cmd](a)


if __name__ == "__main__":
    main()
