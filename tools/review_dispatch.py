"""Per-batch translation reviews through the skill's review_agent.py (decision D8: an Orca worker has no subagents).

    python -X utf8 tools/review_dispatch.py b002 b003 ... [--per 3] [--jobs 3] [--spec claude:claude-opus-5-5:high]

Each review gets docs/reviewer-brief.md, glossary.md, docs/style-reference.md, the translators' reports and the
pairs file (tools/pairs.py) for --per batches; the report lands in work/qa/review/<first>.review.md. A group whose
report exists is skipped. Read each report, fix Critical/Important, put Minors in docs/polish.md.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/review"


def run(group, spec):
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True).stdout
    pairs = OUT / f"{group[0]}.pairs.txt"
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/pairs.py"), "batch", *group, "--out", str(pairs)],
                   cwd=ROOT, check=True, capture_output=True)
    reports = ""
    for b in group:
        for rep in (ROOT / "work/tl/reports").glob("b*.md"):
            text = rep.read_text(encoding="utf-8", errors="replace")
            if b in text.splitlines()[0]:
                reports += "\n".join(x for x in text.splitlines() if re.match(r"(NEW TERM|UNSURE|LONG)", x)) + "\n"
    parts = [(ROOT / "docs/reviewer-brief.md").read_text(encoding="utf-8"),
             "## Glossary\n" + (ROOT / "glossary.md").read_text(encoding="utf-8"),
             "## Style reference\n" + (ROOT / "docs/style-reference.md").read_text(encoding="utf-8"),
             "## Synopsis\n" + (ROOT / "docs/synopsis.md").read_text(encoding="utf-8"),
             "## Translator reports\n" + reports, "## Pairs file\n" + pairs.read_text(encoding="utf-8")]
    out = OUT / f"{group[0]}.review.md"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(skill.strip()) / "scripts/review_agent.py"), spec,
                        "--out", str(out)], input="\n\n".join(parts).encode("utf-8"), cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(f"{' '.join(group)}: exit {r.returncode}, report {'ok' if out.exists() else 'MISSING'}", flush=True)
    return out.exists()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batches", nargs="+")
    ap.add_argument("--per", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--spec", default="claude:claude-opus-5-5:high")
    a = ap.parse_args()
    if bad := [b for b in a.batches if not re.fullmatch(r"b\d{3}", b)]:
        sys.exit(f"bad batch names {bad}")
    OUT.mkdir(parents=True, exist_ok=True)
    groups = [a.batches[i:i + a.per] for i in range(0, len(a.batches), a.per)]
    groups = [g for g in groups if not (OUT / f"{g[0]}.review.md").exists()]
    with ThreadPoolExecutor(a.jobs) as pool:
        ok = sum(pool.map(lambda g: run(g, a.spec), groups))
    print(f"ALL DONE: {ok}/{len(groups)} reports")
    return 0 if ok == len(groups) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
