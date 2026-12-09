"""Review input: JP/EN pairs for reviewers (docs/reviewer-brief.md).

    python -X utf8 tools/pairs.py batch b001 b002 ... --out work/qa/review/r001.txt
    python -X utf8 tools/pairs.py chapters [--out work/qa/story/chapters]   story-pass chapter files

Each batch row becomes `>> id | speaker | JP` / `   EN` (the English as stored, boxes split by `{wait}`, rows by
` / `), with the batch's own neighbours as context. Reads the .out.tsv when the batch is not merged yet.
"""
import argparse
import json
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


CHAPTER_MAX = 350  # entries per chapter file: one story reviewer reads it whole


def chapters(out_dir):
    """One chapter per script file in story order (EVENT0, EVENT1, EVENT2), split into parts of CHAPTER_MAX
    entries. An EVENT2 file that also exists in EVENT1 keeps only the lines the EVENT1 copy lacks (disc-3 variants),
    labelled as such."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.txt"):
        old.unlink()
    disc2 = {}
    for p in sorted((batches.SCRIPT / "eve/EVENT1").glob("*.json")):
        disc2[p.stem] = {e["jp"] for e in json.loads(p.read_text(encoding="utf-8"))["lines"]}
    n = 0
    for d in ("EVENT0", "EVENT1", "EVENT2"):
        for p in sorted((batches.SCRIPT / "eve" / d).glob("*.json")):
            lines = [e for e in json.loads(p.read_text(encoding="utf-8"))["lines"] if e.get("kind") != "printf"]
            note = ""
            if d == "EVENT2" and p.stem in disc2:
                lines = [e for e in lines if e["jp"] not in disc2[p.stem]]
                note = f"(disc 3 variant: only the lines that differ from EVENT1/{p.stem})\n"
            if not lines:
                continue
            for k in range(0, len(lines), CHAPTER_MAX):
                part = lines[k:k + CHAPTER_MAX]
                name = f"{d}_{p.stem}" + (f"_p{k // CHAPTER_MAX + 1}" if len(lines) > CHAPTER_MAX else "")
                body = "".join(f">> {e['id']} | {batches.speaker(e)} | {show(e['jp'])}\n   {show(e.get('en', ''))}\n"
                               for e in part)
                (out_dir / f"{name}.txt").write_text(f"# chapter {name}\n{note}{body}", encoding="utf-8")
                n += 1
    print(f"{n} chapter files in {out_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["batch", "chapters"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/story/chapters")
    a = ap.parse_args()
    if a.cmd == "chapters":
        return chapters(a.out)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(batch_pairs(a.names), encoding="utf-8")
    print(a.out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
