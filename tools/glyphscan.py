"""Leftover-Japanese scan of a marker tour: decode the `JP` lines of tools/lua/probe_glyph.lua.

    python -X utf8 tools/debug/warp.py --all --build --debugger --probe tools/lua/probe_glyph.lua
    python -X utf8 tools/glyphscan.py [LOGDIR..]     # default: every work/qa/warp/*/ with a log.txt

The probe logs, per frame and per caller chain (bt = the first three return addresses on the stack above the glyph
lookup EXE 0x8001C5C4), the Japanese glyphs drawn. A typewriter box logs every prefix of its text, so a text that
is a prefix of a later text of the same chain in the same run is dropped. Output:
  work/qa/glyphscan.tsv      scene, frame, chain, text (one row per distinct text)
  stdout                     one line per chain: scenes, texts, a sample
Exit 1 when any Japanese was drawn (the marker build should draw none outside graphics).
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WARP = ROOT / "work/qa/warp"
OUT = ROOT / "work/qa/glyphscan.tsv"
LINE = re.compile(r"JP f(\d+) bt=(\S*) ([0-9A-F]+)\s*$")


def decode(hexs):
    """Probe hex (4 digits per Shift-JIS glyph, 2 per half-width katakana; no separators) -> text."""
    out, i = [], 0
    while i < len(hexs):
        n = 4 if int(hexs[i:i + 2], 16) >= 0x81 and not 0xA1 <= int(hexs[i:i + 2], 16) <= 0xDF else 2
        out.append(bytes.fromhex(hexs[i:i + n]).decode("cp932", errors="replace"))
        i += n
    return "".join(out)


def parse(lines):
    """Probe log lines -> [(frame, chain, text)], prefixes of a later text of the same chain dropped."""
    rows = []
    for ln in lines:
        m = LINE.search(ln)
        if m:
            rows.append((int(m.group(1)), m.group(2), decode(m.group(3))))
    keep = []
    for i, (f, bt, text) in enumerate(rows):
        if any(b == bt and t != text and t.startswith(text) for _, b, t in rows[i + 1:]):
            continue
        keep.append((f, bt, text))
    return keep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="*")
    a = ap.parse_args()
    dirs = [Path(d) for d in a.dirs] or sorted(p.parent for p in WARP.glob("*/log.txt"))
    chains = defaultdict(lambda: {"scenes": set(), "texts": set()})
    rows, probed = [], 0
    for d in dirs:
        log = d / "log.txt"
        if not log.exists():
            continue
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        if not any("probe_glyph: on" in ln for ln in lines):
            continue
        probed += 1
        for f, bt, text in parse(lines):
            rows.append((d.name, f, bt, text))
            chains[bt]["scenes"].add(d.name)
            chains[bt]["texts"].add(text)
    OUT.write_text("scene\tframe\tchain\ttext\n" + "".join(f"{s}\t{f}\t{bt}\t{t}\n" for s, f, bt, t in rows),
                   encoding="utf-8")
    for bt, c in sorted(chains.items(), key=lambda kv: -len(kv[1]["texts"])):
        sample = " | ".join(sorted(c["texts"], key=len, reverse=True)[:3])
        print(f"{bt}\t{len(c['scenes'])} scenes\t{len(c['texts'])} texts\t{sample}")
    print(f"{probed} probed runs, {len(rows)} Japanese texts, {len(chains)} chains -> {OUT}")
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
