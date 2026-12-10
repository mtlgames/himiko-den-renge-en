"""storywaive.py: carry story-pass verdicts across a change that moves only line breaks.

    python -X utf8 tools/storywaive.py OLD_CHAPTER_DIR [--write NAME]

Compares each chapter file in work/qa/story/chapters with its copy in OLD_CHAPTER_DIR (taken before the change):
a chapter whose text differs only in line breaks (` / ` and spaces; the words and their order are the same) keeps
the verdict its reviewer gave, recorded as `fixed` in work/qa/story/verdicts/NAME.tsv with the reason. A chapter
whose words changed is listed for re-review (review_dispatch.py --story CHAPTER ..). Run after
`pairs.py chapters` and `qa_gate.py init`, so the verdict file is newer than the chapter's change.
Used for the balanced re-wrap (batches.py rewrap, phase-7 review finding 3).
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def words(text):
    return text.replace(" / ", " ").split()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old")
    ap.add_argument("--write", metavar="NAME")
    a = ap.parse_args()
    same, changed = [], []
    for new in sorted((STORY / "chapters").glob("*.txt")):
        old = Path(a.old) / new.name
        if not old.is_file():
            changed.append(new.stem)
            continue
        n, o = new.read_text(encoding="utf-8"), old.read_text(encoding="utf-8")
        if n != o:
            (same if words(n) == words(o) else changed).append(new.stem)
    print(f"line breaks only: {len(same)}; words changed (re-review): {len(changed)} {' '.join(changed)}")
    if a.write and same:
        out = STORY / "verdicts" / f"{a.write}.tsv"
        stamp = time.strftime("%Y-%m-%d")
        out.write_text("".join(f"{c}\tfixed\t{stamp} line breaks only (balanced re-wrap, batches.py rewrap); "
                               f"words identical to the reviewed text (tools/storywaive.py)\n" for c in same),
                       encoding="utf-8")
        print(out)
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
