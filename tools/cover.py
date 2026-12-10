"""Text coverage of event lines (phase 8 gate; references/emulator-qa.md §Text coverage, docs/re/flow.md).

    python -X utf8 tools/cover.py strings              # work/qa/cover/strings.tsv: id <TAB> key, from the build's bytes
    python -X utf8 tools/debug/warp.py SCENE.. --build --root cover --probe tools/lua/probe_cover.lua --jobs 3
    python -X utf8 tools/cover.py report [--list]      # textcover.py over work/qa/cover, waivers docs/text_unshown.tsv
    python -X utf8 tools/cover.py files                # shown / total per EVE file (which scenes to add or extend)

Key = h*31 + byte mod 2^32 over the bytes the reader copies into its line buffer (tools/insert.eve_line_bytes, the
same bytes the build writes to the bank), so it does not depend on where the bank put the line. The probe
tools/lua/probe_cover.lua hashes the two reader buffers every frame and logs `TEXT <key>`. Lines with identical
bytes share a key: showing one shows them all (same text, same box). Choice (op 87/C0) and printf entries are not
in the line buffers; they are listed by `report --list` under their own heading, not in strings.tsv.
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import eve  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

COVER = ROOT / "work/qa/cover"
STRINGS = COVER / "strings.tsv"
WAIVE = ROOT / "docs/text_unshown.tsv"


def key(b: bytes) -> int:
    h = 0
    for c in b:
        if c == 0:
            break
        h = (h * 31 + c) % 4294967296
    return h


def line_keys():
    """(id, file, key) for every op-85 line, from the original EVE bytes and the script's en, as the build does."""
    import build
    for doc in insert.eve_docs():
        first = doc["copies"][0]
        disc, rel = first.split("/", 1)
        data = (build.unpack(int(disc[4:])) / "tree" / rel).read_bytes()
        entries = {e["id"].split("@", 1)[1]: e for e in doc["lines"]}
        for o in eve.parse(data, eve.dialect_for(doc["file"])):
            if o.text:
                at, raw = o.text
                e = entries[f"{o.off:05X}"]
                yield e["id"], doc["file"], key(insert.eve_line_bytes(e, raw, "normal", {}))


def cmd_strings(_):
    COVER.mkdir(parents=True, exist_ok=True)
    rows = list(line_keys())
    STRINGS.write_text("".join(f"{i}\t{k:08X}\n" for i, _, k in rows), encoding="utf-8")
    dup = sum(n - 1 for n in Counter(k for _, _, k in rows).values() if n > 1)
    print(f"{len(rows)} lines -> {STRINGS} ({dup} share a key with an earlier line)")


def shown():
    import re
    out = set()
    for log in COVER.glob("**/log.txt"):
        out.update(int(a, 16) for a in re.findall(r"^TEXT ([0-9A-Fa-f]+)", log.read_text(encoding="utf-8", errors="replace"), re.M))
    return out


def cmd_files(_):
    seen = shown()
    tot, hit = Counter(), Counter()
    for i, k in (r.split("\t") for r in STRINGS.read_text(encoding="utf-8").splitlines()):
        f = i.split("@")[0]
        tot[f] += 1
        hit[f] += int(k, 16) in seen
    for f in sorted(tot):
        print(f"{f}\t{hit[f]}/{tot[f]}")
    print(f"total\t{sum(hit.values())}/{sum(tot.values())}")


def cmd_report(a):
    args = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/textcover.py"), str(COVER), str(STRINGS)]
    if WAIVE.is_file():
        args += ["--waive", str(WAIVE)]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    lines = r.stdout.splitlines()
    if a.list:
        print("\n".join(lines))
    else:
        print("\n".join(lines[-1:]))
    return r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("strings").set_defaults(fn=cmd_strings)
    sub.add_parser("files").set_defaults(fn=cmd_files)
    p = sub.add_parser("report")
    p.add_argument("--list", action="store_true")
    p.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
