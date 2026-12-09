"""Summarise review reports: the Critical and Important sections and the Assessment, Minor counts.

    python -X utf8 tools/review_digest.py work/qa/review/b002.review.md ...
"""
import re
import sys
from pathlib import Path


def sections(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"#{2,4}\s*(Critical|Important|Minor|Assessment)", line)
        if m:
            cur = m[1]
            out.setdefault(cur, [])
        elif re.match(r"#{2,4}\s", line):
            cur = None
        elif cur and line.strip():
            out[cur].append(line)
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for p in sys.argv[1:]:
        s = sections(Path(p).read_text(encoding="utf-8"))
        minors = sum(1 for x in s.get("Minor", []) if re.match(r"\s*[-*] ", x))
        print(f"=== {Path(p).name}: minors {minors}")
        for k in ("Critical", "Important", "Assessment"):
            body = [x for x in s.get(k, []) if x.strip().lower() not in ("none", "none.", "- none", "- none.")]
            if body:
                print(f"[{k}]")
                print("\n".join(body))
