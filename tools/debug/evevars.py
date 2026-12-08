"""Which EVE variables each script tests against constants (`var == c`), to pick warp pokes.

  python -X utf8 tools/debug/evevars.py [FILE.EVE..]   (default: every EVE on the three discs, once per name)

Byte pattern of a test in an expression: var token 0x11+B, index `10 lo hi 00`, `29` (==), `10 lo hi`.
Prints per file: var B.I -> sorted constants (first 12), most-tested var first.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAT = re.compile(rb"([\x11-\x1f])\x10(..)\x00\x29\x10(..)", re.S)


def tests(data):
    out = defaultdict(set)
    n = Counter()
    for m in PAT.finditer(data):
        b = m.group(1)[0] - 0x11
        i = int.from_bytes(m.group(2), "little")
        c = int.from_bytes(m.group(3), "little", signed=True)
        out[(b, i)].add(c)
        n[(b, i)] += 1
    return out, n


def files(args):
    if args:
        return [Path(a) for a in args]
    seen, res = set(), []
    for disc in (1, 2, 3):
        for p in sorted((ROOT / f"work/disc{disc}/tree").glob("EVENT*/*.EVE")):
            if (p.parent.name, p.name) not in seen:
                seen.add((p.parent.name, p.name))
                res.append(p)
    return res


def main():
    for p in files(sys.argv[1:]):
        out, n = tests(p.read_bytes())
        parts = []
        for k, _ in n.most_common(4):
            vals = sorted(out[k])
            parts.append(f"v{k[0]}.{k[1]}:{','.join(map(str, vals[:12]))}{'...' if len(vals) > 12 else ''}")
        print(f"{p.parent.name}/{p.stem:10} {'  '.join(parts)}")


if __name__ == "__main__":
    main()
