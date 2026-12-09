"""Run translator agents as headless Claude Code sessions (an Orca worker has no subagents).

    python -X utf8 tools/tl_dispatch.py b001 b002 ... [--per 4] [--jobs 6] [--model opus]

Each agent gets the one-line dispatch "Read docs/translator-brief.md and follow it for batches ..." with up to
--per batches, as the plugin's translator agent (tools Read, Write, Edit, Bash). --jobs agents run at once. A batch
whose .out.tsv already passes `batches.py check` is skipped. Reports: work/tl/reports/<first batch>.md; then run
`batches.py check`/`merge` yourself.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "work/tl/reports"


def passes(batch):
    if not (ROOT / f"work/tl/{batch}.out.tsv").exists():
        return False
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/batches.py"), "check", batch],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0


def agent_file():
    """The plugin's translator agent (its .md body as the prompt) as an --agents JSON file: headless sessions may
    not have the plugin installed."""
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True).stdout
    md = (Path(skill.strip()).parents[1] / "agents/translator.md").read_text(encoding="utf-8")
    _, head, body = md.split("---", 2)
    desc = next(x.split(":", 1)[1].strip() for x in head.splitlines() if x.startswith("description:"))
    out = REPORTS / "agents.json"
    out.write_text(json.dumps({"translator": {"description": desc, "prompt": body.strip(),
                                              "tools": ["Read", "Write", "Edit", "Bash"]}}), encoding="utf-8")
    return out


def run(group, model):
    prompt = f"Read docs/translator-brief.md and follow it for batches {' '.join(group)}."
    exe = shutil.which("claude") or sys.exit("claude not on PATH")
    cmd = [exe, "-p", "--agents", str(REPORTS / "agents.json"), "--agent", "translator", "--model", model,
           # dontAsk: anything not allowed here is denied (no bypass); Bash only for the batch check/fit commands
           # (Edit(path) rules cover Write too; Claude Code checks each subcommand of a compound command)
           "--permission-mode", "dontAsk", "--allowedTools", "Read(./**)", "Glob(./**)", "Grep(./**)",
           "Edit(work/tl/**)", "Bash(python -X utf8 tools/batches.py check:*)",
           "Bash(python -X utf8 tools/batches.py fit:*)"]
    r = subprocess.run(cmd, input=prompt.encode("utf-8"), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = REPORTS / f"{group[0]}.md"
    out.write_bytes(f"# {' '.join(group)} (exit {r.returncode})\n\n".encode() + r.stdout)
    ok = [b for b in group if passes(b)]
    print(f"{' '.join(group)}: exit {r.returncode}, passing {len(ok)}/{len(group)}", flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batches", nargs="+")
    ap.add_argument("--per", type=int, default=4)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--model", default="opus")
    a = ap.parse_args()
    if bad := [b for b in a.batches if not re.fullmatch(r"b\d{3}", b)]:
        sys.exit(f"bad batch names {bad}")
    REPORTS.mkdir(parents=True, exist_ok=True)
    agent_file()
    todo = [b for b in a.batches if not passes(b)]
    groups = [todo[i:i + a.per] for i in range(0, len(todo), a.per)]
    print(f"{len(todo)} batches in {len(groups)} agents, {a.jobs} at a time", flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        done = sum(len(x) for x in pool.map(lambda g: run(g, a.model), groups))
    print(f"ALL DONE: {done}/{len(todo)} passing")
    return 0 if done == len(todo) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
