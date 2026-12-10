"""Visual QA of the screen tour with the review agent (Orca workers have no subagents; decision D8).

    python -X utf8 tools/vqa.py sheets [SCENE..]     # work/qa/tour/<scene>/vqa*.png: build | original, full size
    python -X utf8 tools/vqa.py init                 # qa_gate init: work/qa/tour/*/vqa*.png, build/build.sha1
    python -X utf8 tools/vqa.py todo [--size 12]     # qa_gate todo -> work/qa/chunks/chunk_<round>_NNN.txt
    python -X utf8 tools/vqa.py run CHUNK.. [--jobs 3] [--spec claude:claude-opus-5-5:high]
    python -X utf8 tools/vqa.py check                # qa_gate check

The tour: `tools/debug/warp.py --all --build --root tour` (and `--root tour_jp` on rom/ for the original's sheets).
Stress saves (references/emulator-qa.md §Stress saves): the menu scenes with `--sav work/saves/stress_max.mcd` and
`--root tour/stress` (`tour_jp/stress` on rom/), then `vqa.py sheets --root tour/stress`. stress_max.mcd =
edit_rich.mcd (money 9999) + `save.py set --byte 0x830+i=99` (i 0..95, map store) and `--byte 0x4CB+i=99`
(i 0..47, gifts).
`run` sends each chunk to the review agent with docs/visual-qa-brief.md and the sheet paths; the agent's last message is the verdict lines. Lines for ids in the chunk go to work/qa/verdicts/<chunk>.tsv
(the raw answer stays in work/qa/vqa_out/). A chunk whose answer misses ids writes nothing for them: run it again.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

QA = ROOT / "work/qa"
MANIFEST = QA / "manifest.tsv"
VERDICTS = QA / "verdicts"
SPEC = "claude:claude-opus-5-5:high"


def gate(*args):
    return subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), *map(str, args)],
                           cwd=ROOT)


def sheets(root: str, scenes) -> None:
    """work/qa/<root>/<scene>/vqa.png (+ vqa_2.png..): the frames from the warp on at full size, duplicates dropped,
    each paired with the original's frame of the same number (tour/.. -> tour_jp/..; build left | original right)."""
    for d in sorted((QA / root).iterdir()):
        if not d.is_dir() or (scenes and d.name not in scenes):
            continue
        log = d / "log.txt"
        m = re.search(r"^warp f(\d+)", log.read_text(encoding="utf-8", errors="replace"), re.M) if log.exists() \
            else None
        jp = QA / root.replace("tour", "tour_jp", 1) / d.name
        if not m or not jp.is_dir():
            print(f"{d.name}: skipped ({'no warp' if not m else 'no tour_jp'})")
            continue
        for old in d.glob("vqa*.png"):
            old.unlink()
        subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/sheet.py"), str(d), "--from",
                         m.group(1), "--div", "1", "--changed", "0.02", "--compare", str(jp), "--max", "8",
                         "--out", str(d / "vqa.png")], cwd=ROOT, stdout=subprocess.DEVNULL)


def prompt_for(chunk: Path) -> tuple:
    rows = [ln.split("\t") for ln in chunk.read_text(encoding="utf-8").splitlines() if ln.strip()]
    lines = []
    for sid, path in rows:
        lines.append(f"{sid}\t{(ROOT / path).resolve() if not Path(path).is_absolute() else path}")
    brief = (ROOT / "docs/visual-qa-brief.md").read_text(encoding="utf-8")
    text = (brief + f"\n\n## Your chunk ({len(rows)} sheets)\nRepo root: {ROOT}\n"
            "Scene notes: tools/debug/scenes.tsv. Glossary: glossary.md (read in parts).\n\n"
            + "\n".join(lines)
            + "\n\nRead every sheet. End with the verdict lines only:"
            " exactly one `id<TAB>ok|issue<TAB>note` line per id above, using the ids exactly as given.\n")
    return [r[0] for r in rows], text


def run_chunk(chunk: Path, spec: str) -> str:
    ids, text = prompt_for(chunk)
    out = QA / "vqa_out" / (chunk.stem + ".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    rc = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec,
                         "--out", str(out)], input=text, text=True, encoding="utf-8", cwd=ROOT,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    if rc or not out.exists():
        return f"{chunk.stem}: review agent failed (rc {rc})"
    want, got = set(ids), {}
    for ln in out.read_text(encoding="utf-8").splitlines():
        parts = ln.strip().strip("`").split("\t")
        if len(parts) >= 2 and parts[0] in want and parts[1] in ("ok", "issue"):
            got[parts[0]] = (parts[1], " ".join(parts[2:]).strip())
    VERDICTS.mkdir(parents=True, exist_ok=True)
    if got:
        (VERDICTS / (chunk.stem + ".tsv")).write_text(
            "".join(f"{i}\t{v}\t{n}\n" for i, (v, n) in sorted(got.items())), encoding="utf-8")
    missing = sorted(want - set(got))
    issues = [f"  {i}: {n}" for i, (v, n) in sorted(got.items()) if v == "issue"]
    return (f"{chunk.stem}: {len(got)}/{len(ids)} verdicts, {len(issues)} issues"
            + (f", missing {' '.join(missing)}" if missing else "") + "".join("\n" + x for x in issues))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sheets", "init", "todo", "run", "check"])
    ap.add_argument("chunks", nargs="*", help="run: chunk files; sheets: scenes (default all)")
    ap.add_argument("--size", type=int, default=12)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--spec", default=SPEC)
    ap.add_argument("--root", default="tour", help="sheets: run root under work/qa (tour/stress for the stress"
                    " saves); the original's frames come from the same path with tour -> tour_jp")
    a = ap.parse_args()
    if a.cmd == "sheets":
        return sheets(a.root, set(a.chunks))
    if a.cmd == "init":
        # ids: <scene>/vqa, and stress/<scene>/vqa for the stress-save runs (warp.py --root tour/stress)
        return gate("init", MANIFEST, QA / "tour", "--glob", "vqa*.png", "--build", ROOT / "build/build.sha1")
    if a.cmd == "todo":
        return gate("todo", MANIFEST, VERDICTS, "--size", a.size, "--out-dir", QA / "chunks")
    if a.cmd == "check":
        return gate("check", MANIFEST, VERDICTS)
    with ThreadPoolExecutor(a.jobs) as ex:
        for r in ex.map(lambda c: run_chunk(Path(c), a.spec), a.chunks):
            print(r, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
