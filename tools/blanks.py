"""blanks.py: drawn EXE/overlay strings whose English drops the JP's leading/trailing blanks (ASCII or 　).

    python -X utf8 tools/blanks.py

Prints id, groups, JP (lead, trail) blanks, English (lead, trail), JP, English. Padding is often layout (centring,
a column, the separator before a strcat'd field): settle each with a shot (docs/polish.md, phase-7 review minors).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batches  # noqa: E402

BLANK = " 　"


def edge(s):
    s = re.sub(r"\{wait\}$", "", s)
    return len(s) - len(s.lstrip(BLANK)), len(s) - len(s.rstrip(BLANK))


def main():
    n = 0
    for _, _, lines in batches.docs(("bin",)):
        for e in lines:
            if e.get("en") and batches.drawn_groups(e) and edge(e["jp"]) != (0, 0) and edge(e["jp"]) != edge(e["en"]):
                n += 1
                print(e["id"], ",".join(batches.drawn_groups(e)), edge(e["jp"]), edge(e["en"]), repr(e["jp"]),
                      repr(e["en"]), sep="\t")
    print(f"{n} strings")


if __name__ == "__main__":
    main()
