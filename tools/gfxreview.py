"""Run read-only graphics-text reviews over gfxsheets output, in parallel chunks (review agent from docs/decisions.md).

    python -X utf8 tools/gfxreview.py work/gfx/sweep1 [--chunk 8] [--jobs 5] [--spec claude:claude-opus-5-5:high]
Writes SWEEP/review/chunk_NN.tsv (one reviewer's verdict per chunk) and prints chunks that failed. Re-running skips
chunks whose output exists and is non-empty.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill import SKILL  # noqa: E402

PROMPT = """You are reviewing contact sheets of every image decoded from a Japanese PlayStation game's disc, for a
fan translation. Each sheet is a grid of images; each cell is labelled with a yellow number like #123 at its top-left.
Your job: find every cell whose image contains TEXT drawn into the picture (Japanese kana/kanji, or English/romaji
letters, digits used as text, logos with lettering). Ignore cells with no lettering (portraits, masks, backgrounds,
effects). Be thorough: small labels, vertical text, faint text, and text inside a corner of a big picture all count.

Sheets (read each image file with your Read tool):
{sheets}

Answer with ONLY a TSV block, one line per cell with text, columns:
cell<TAB>sheet<TAB>language (jp/en/mixed)<TAB>kind (logo, title card, story card, name plate, menu label, button, number, sign, credits, other)<TAB>transcription (best effort, Japanese as written; '...' for long passages, give the first line)
After the TSV, one line: REVIEWED: <comma list of the sheet file names you actually opened>
If a sheet has no text cells, it still goes in REVIEWED."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep")
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--spec", default="claude:claude-opus-5-5:high")
    ap.add_argument("--only", help="substring of sheet names to include")
    a = ap.parse_args()
    sw = Path(a.sweep).resolve()
    sheets = [l.split("\t")[0] for l in (sw / "sheets/sheets.tsv").open(encoding="utf-8")]
    if a.only:
        sheets = [s for s in sheets if a.only in s]
    outd = sw / "review"
    outd.mkdir(exist_ok=True)
    chunks = [sheets[i:i + a.chunk] for i in range(0, len(sheets), a.chunk)]

    def run(k):
        out = outd / f"chunk_{k + 1:02d}.tsv"
        if out.exists() and out.stat().st_size > 0:
            return k, 0
        paths = [(sw / "sheets" / s).as_posix() for s in chunks[k]]
        prompt = PROMPT.format(sheets="\n".join(paths))
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), a.spec,
                            "--out", str(out)], input=prompt, text=True, encoding="utf-8",
                           capture_output=True)
        return k, r.returncode

    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(run, range(len(chunks))))
    bad = [k + 1 for k, rc in res if rc]
    print(f"{len(chunks)} chunks; failed: {bad or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
