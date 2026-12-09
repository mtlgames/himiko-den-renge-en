"""Polish pass (docs/polish.md): turn each review report's Minor findings into a fix batch a translator agent edits.

    python -X utf8 tools/polish.py prep [REPORT ...]        one fix batch per unticked report line in docs/polish.md
    python -X utf8 tools/polish.py sweep FINDINGS.md REGEX [--field en|jp|id]   one fix batch of the lines matching
    python -X utf8 tools/polish.py rename Old=New ...       one fix batch renaming every line (D14/D16 rulings)
    python -X utf8 tools/polish.py fix FIXES.tsv FINDINGS.md   one fix batch from hand-written `id<TAB>English` rows
    python -X utf8 tools/polish.py copies FINDINGS.md JP ...  every copy of these lines, each with its scene context
    python -X utf8 tools/polish.py dispatch bNNN ... [--jobs 2] [--model opus]   translator agents (docs/polish-brief.md)

prep writes, per report, work/tl/bNNN.tsv (the lines its Minors name, batch format), work/tl/bNNN.cur.tsv (their
current English as a translator would write it) and work/tl/polish/bNNN.md (the report's Minor section), numbering on
from the last batch; work/tl/polish/map.tsv records report -> batch. Ids come from full ids in the Minor section and
from bare offsets (`041F3`) matched against the batches the polish.md line names. A story report line
(`- [ ] docs/reviews/story/CHAPTER.md Minors (story)`) takes offsets in the chapter's own file plus their copies on
the other discs, and a chapter's _pN reports share one batch. dispatch runs the plugin's
translator agent on each (tools/tl_dispatch.py machinery); then `batches.py check`/`merge bNNN --overwrite` yourself
and tick the polish.md line.
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batches as B  # noqa: E402
import tl_dispatch as T  # noqa: E402

ROOT = B.ROOT
POLISH = ROOT / "docs/polish.md"
OUT = B.TL / "polish"
FULL_ID = re.compile(r"\b[A-Z][A-Z0-9_]*(?:/[A-Z0-9_]+)*@[0-9A-Fa-f]{4,8}(?:\.\d+)?")
BARE = re.compile(r"(?<![@0-9A-Za-z_])@?([0-9A-F]{5}|8[0-9A-F]{7})(?:\.\d+)?(?![0-9A-Za-z])")  # 041F3, `, @031B6`


def batch_names(spec):
    """'b113-b115' / 'b005, b006, b008' -> names."""
    names = []
    for a, b in re.findall(r"b(\d{3})(?:-b(\d{3}))?", spec):
        names += [f"b{n:03d}" for n in range(int(a), int(b or a) + 1)]
    return names


def report_lines():
    """(report path, batches named, polish.md line) per unticked report line. A story report
    (`docs/reviews/story/CHAPTER.md Minors (story)`) names no batches: None."""
    for line in POLISH.read_text(encoding="utf-8").splitlines():
        m = re.match(r"- \[ \] (docs/reviews/\S+\.review\.md) Minors \(([^)]*)\)", line)
        if m:
            yield ROOT / m[1], batch_names(m[2]), line
        m = re.match(r"- \[ \] (docs/reviews/story/\S+\.md) Minors \(story\)", line)
        if m:
            yield ROOT / m[1], None, line


def story_ids(minors, chapter, entries):
    """The ids a story report's Minors name: full ids, and offsets (`0x01121`, `@06A42`, `06A42`) in the
    chapter's own file (EVENT1_FIE_C_02_p3 -> EVENT1/FIE_C_02), then their copies on the other discs."""
    disc, name = re.sub(r"_p\d+$", "", chapter).split("_", 1)
    ids = [i for i in FULL_ID.findall(minors) if i in entries]
    for off in re.findall(r"(?:0x|@|\b)([0-9A-F]{5})\b", minors):
        if f"{disc}/{name}@{off}" in entries:
            ids.append(f"{disc}/{name}@{off}")
    return with_counterparts([i for i in dict.fromkeys(ids) if entries[i].get("en")], entries)


def with_counterparts(ids, entries):
    """ids plus the copy of each in the same-named file on every other disc: the same offset, or where that
    file is shifted (EVENT2/FIE_C_03), the line with the same Japanese and the same Japanese on each side."""
    fname = lambda x: x.rsplit("/", 1)[-1].split("@")[0].upper()  # noqa: E731
    keys = [i for i in entries if entries[i].get("en")]
    pos = {k: n for n, k in enumerate(keys)}
    near = lambda i: tuple(entries[keys[p]]["jp"] if 0 <= p < len(keys) and fname(keys[p]) == fname(i)  # noqa: E731
                           else None for p in (pos[i] - 1, pos[i], pos[i] + 1))
    out = list(ids)
    for i in ids:
        if "/" not in i:  # EXE/overlay strings have no disc copies
            continue
        tail = i.split("/", 1)[1]
        same = [k for k in keys if k.split("/", 1)[-1] == tail and k != i and entries[k]["jp"] == entries[i]["jp"]]
        have = {i.split("/")[0]} | {k.split("/")[0] for k in same}
        ctx = near(i)
        out += same + [k for k in keys if fname(k) == fname(i) and k.split("/")[0] not in have and near(k) == ctx]
    return list(dict.fromkeys(out))


def minor_section(text):
    m = re.search(r"^#+ *Minor.*?$(.*?)(?=^#+ |\Z)", text, re.S | re.M)
    return m[1].strip() if m else ""


def latest_out():
    """id -> the newest translator cell (the highest batch's .out.tsv that holds it)."""
    cell = {}
    for p in B.existing():
        out = p.with_name(p.stem + ".out.tsv")
        if out.exists():
            for r in B.read_tsv(out):
                cell[r[0]] = "\t".join(r[1:])
    return cell


def current(entry, cell):
    """The English as a translator cell: the newest .out.tsv cell if it still gives the stored text, else the
    stored text unwrapped (wrap rows joined by spaces, choice options by ' / ')."""
    en = entry.get("en", "")
    if cell is not None and B.to_stored(entry, cell) == en:
        return cell
    if B.form_of(entry) == "dlg":
        return "{wait}".join(" ".join(box.split("\n")) for box in en.split("{wait}"))
    if B.form_of(entry) == "choice":
        return " / ".join(en.split("\n"))
    return en.replace("\n", "\\n")


def ids_for(minors, names, entries):
    """The translated ids a Minor section names: full ids, FILE@OFF short forms (the named batches' line first,
    else every disc's copy) and bare offsets in the named batches."""
    pool = [r[0] for b in names if (B.TL / f"{b}.tsv").exists() for r in B.read_tsv(B.TL / f"{b}.tsv")]
    tail = lambda x: x.rsplit("/", 1)[-1].upper()  # noqa: E731
    ids = []
    for i in FULL_ID.findall(minors):
        if i in entries:
            ids.append(i)
        else:
            ids += [x for x in pool if tail(x) == i.upper()] or [x for x in entries if tail(x) == i.upper()]
    for off in BARE.findall(minors):
        ids += [i for i in pool if re.fullmatch(re.escape(off) + r"(?:\.\d+)?", i.split("@")[1], re.I)]
    return list(dict.fromkeys(i for i in ids if entries[i].get("en")))


def prep(only):
    entries = B.index()
    cells = latest_out()
    OUT.mkdir(parents=True, exist_ok=True)
    mp = OUT / "map.tsv"
    done = {r[0] for r in B.read_tsv(mp)} if mp.exists() else set()
    n = max((int(p.stem[1:]) for p in B.existing()), default=0)
    rows, groups = [], {}
    for report, names, _ in report_lines():
        rel = report.relative_to(ROOT).as_posix()
        if rel in done or (only and report.name not in only and rel not in only):
            continue
        minors = minor_section(report.read_text(encoding="utf-8"))
        if names is None:  # story report: one batch per chapter, its _pN parts together
            ids = story_ids(minors, report.stem, entries)
            head = f"## {rel} (chapter work/qa/story/chapters/{report.stem}.txt)"
        else:
            ids = ids_for(minors, names, entries)
            head = f"# Minor findings from {rel} (batches {' '.join(names)})"
        if not ids:
            print(f"{rel}: no ids found, nothing written")
            continue
        g = groups.setdefault(re.sub(r"_p\d+$", "", report.stem) if names is None else rel, [])
        g.append((rel, ids, f"{head}\n\n{minors}\n"))
    for parts in groups.values():
        n += 1
        name = f"b{n:03d}"
        ids = list(dict.fromkeys(i for _, ii, _ in parts for i in ii))
        write_batch(name, ids, "\n".join(t for _, _, t in parts), entries, cells)
        for rel, ii, _ in parts:
            rows.append(f"{rel}\t{name}\t{len(ii)}")
            print(f"{rel} -> {name}: {len(ii)} lines")
    with mp.open("a", encoding="utf-8", newline="\n") as f:
        f.writelines(r + "\n" for r in rows)


def write_batch(name, ids, findings, entries, cells):
    tsv = [f"{i}\t{B.speaker(entries[i])}\t{B.form_of(entries[i])}\t{B.limit_label(entries[i])}\t"
           f"{B.shown(entries[i]['jp'])}" for i in ids]
    (B.TL / f"{name}.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8", newline="\n")
    cur = [f"{i}\t{current(entries[i], cells.get(i))}" for i in ids]
    (B.TL / f"{name}.cur.tsv").write_text("\n".join(cur) + "\n", encoding="utf-8", newline="\n")
    (OUT / f"{name}.md").write_text(findings, encoding="utf-8", newline="\n")
    B.write_terms(name)


def sweep(findings_path, pattern, field, ids_re=None):
    """One fix batch of every translated line whose `field` (en, jp or id) matches the regex (and whose id matches
    --ids); the findings file says what to do with them. Identical Japanese is listed once."""
    entries, cells = B.index(), latest_out()
    seen, ids = set(), []
    for i, e in entries.items():
        if ids_re and not re.search(ids_re, i):
            continue
        if e.get("en") and re.search(pattern, i if field == "id" else e.get(field, "")) and e["jp"] not in seen:
            seen.add(e["jp"])
            ids.append(i)
    if not ids:
        return print("no lines match")
    n = max(int(p.stem[1:]) for p in B.existing()) + 1
    OUT.mkdir(parents=True, exist_ok=True)
    write_batch(f"b{n:03d}", ids, Path(findings_path).read_text(encoding="utf-8"), entries, cells)
    print(f"b{n:03d}: {len(ids)} lines")


def run(name, model):
    prompt = f"Read docs/polish-brief.md and follow it for fix batch {name}."
    exe = shutil.which("claude") or sys.exit("claude not on PATH")
    cmd = [exe, "-p", "--agents", str(T.REPORTS / "agents.json"), "--agent", "translator", "--model", model,
           "--permission-mode", "dontAsk", "--allowedTools", "Read(./**)", "Glob(./**)", "Grep(./**)",
           "Edit(work/tl/**)", "Bash(python -X utf8 tools/batches.py check:*)",
           "Bash(python -X utf8 tools/batches.py fit:*)"]
    r = subprocess.run(cmd, input=prompt.encode("utf-8"), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (OUT / f"{name}.report.md").write_bytes(f"# {name} (exit {r.returncode})\n\n".encode() + r.stdout)
    ok = T.passes(name)
    print(f"{name}: exit {r.returncode}, {'passing' if ok else 'FAILING'}", flush=True)
    return ok


def rename(pairs):
    """A rename ruling (D14, D16): one fix batch of every line whose English has an OLD name as a word (every
    copy listed, since copies may differ by field), its .out.tsv written with NEW; merge it with
    `--overwrite --no-copies`. A pair `rouga=roga` with no capital also matches inside words."""
    entries, cells = B.index(), latest_out()
    subs = []
    for p in pairs:
        old, new = p.split("=", 1)
        pat = re.compile(rf"\b{re.escape(old)}\b") if old[0].isupper() else re.compile(re.escape(old))
        subs.append((pat, new))
    # match the unwrapped text: a wrap may split a phrase ("town\nwatch")
    ids = [i for i, e in entries.items() if e.get("en") and any(p.search(current(e, cells.get(i))) for p, _ in subs)]
    if not ids:
        return print("no lines match")
    n = max(int(p.stem[1:]) for p in B.existing()) + 1
    name = f"b{n:03d}"
    OUT.mkdir(parents=True, exist_ok=True)
    write_batch(name, ids, f"# Rename ({' '.join(pairs)}): generated by polish.py rename\n", entries, cells)
    rows = []
    for i in ids:
        en = current(entries[i], cells.get(i))
        for p, new in subs:
            en = p.sub(new, en)
        rows.append(f"{i}\t{en}")
    (B.TL / f"{name}.out.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{name}: {len(ids)} lines; check, then merge {name} --overwrite --no-copies")


STUTTER = re.compile(r"\b([A-Z][a-z]{0,2})-([A-Z])([a-z']+)")


def stutter():
    """Style rule (glossary Style rules): a stutter is lowercase after the hyphen ("Wh-what", "S-sorry"); "I-I"
    and names ("K-Kutani-sama") keep their capital. One fix batch, every copy listed; merge --overwrite
    --no-copies."""
    entries, cells = B.index(), latest_out()
    keep = {"OK", "Mother", "Father"} | {w for _, ens, _ in B.glossary() for en in ens
                                         for w in re.findall(r"[A-Z][a-z']+", en)}

    def fix(m):
        word = m[2] + m[3]
        # I'll / I'm, a name or a name stretched ("Tadamiii")
        if (m[2] == "I" and m[3][0] == "'") or any(word == k or (word.startswith(k) and len(k) >= 2 and
                                                   set(word[len(k):]) <= set(k[-1])) for k in keep):
            return m[0]
        if not word.lower().startswith(m[1].lower()):
            return m[0]
        return f"{m[1]}-{m[2].lower()}{m[3]}"
    rows = []
    for i, e in entries.items():
        if e.get("en"):
            cur = current(e, cells.get(i))
            new = STUTTER.sub(fix, cur)
            if new != cur:
                rows.append((i, new))
    if not rows:
        return print("no stutters to fix")
    n = max(int(p.stem[1:]) for p in B.existing()) + 1
    name = f"b{n:03d}"
    write_batch(name, [i for i, _ in rows], "# Stutter capitals: lowercase after the hyphen (polish.py stutter)\n",
                entries, cells)
    (B.TL / f"{name}.out.tsv").write_text("".join(f"{i}\t{en}\n" for i, en in rows), encoding="utf-8",
                                          newline="\n")
    print(f"{name}: {len(rows)} lines; check, then merge {name} --overwrite --no-copies")


def fix(fixes_path, findings_path):
    """Story-pass fixes written by hand: FIXES.tsv rows `id<TAB>English` (translator cell form). A full id
    (EVENT1/CHR_01@042F6) is that line only; a short FILE@OFF (CHR_01@042F6) is every disc's copy: the same
    offset, or, where a disc's file is shifted (EVENT2/FIE_C_03), the line of that file with the same Japanese
    and the same Japanese on each side. No dedup by Japanese, so identical lines can get different English.
    Writes the batch and its .out.tsv; merge it with `--overwrite --no-copies`."""
    entries, cells = B.index(), latest_out()
    tail = lambda x: x.rsplit("/", 1)[-1].upper()  # noqa: E731
    rows = []
    for r in B.read_tsv(Path(fixes_path)):
        if not r or not r[0].strip() or r[0].startswith("#"):
            continue
        key, en = r[0].strip(), "\t".join(r[1:])
        ids = [key] if key in entries else [i for i in entries if tail(i) == key.upper()]
        if not ids or any(not entries[i].get("en") for i in ids):
            sys.exit(f"{key}: no translated line with that id")
        if key not in entries:  # shifted copies on other discs
            ids = with_counterparts(ids[:1], entries)
        rows += [(i, en) for i in ids]
    if len({i for i, _ in rows}) != len(rows):
        sys.exit("an id is listed twice")
    n = max(int(p.stem[1:]) for p in B.existing()) + 1
    name = f"b{n:03d}"
    write_batch(name, [i for i, _ in rows], Path(findings_path).read_text(encoding="utf-8"), entries, cells)
    (B.TL / f"{name}.out.tsv").write_text("".join(f"{i}\t{en}\n" for i, en in rows), encoding="utf-8",
                                          newline="\n")
    print(f"{name}: {len(rows)} lines; check, then merge {name} --overwrite --no-copies")


def copies(findings_path, jps):
    """Dedup repair: one fix batch of every copy of each Japanese line in JPS (shown form, ` / ` for newlines,
    exact), each with its own row, and the findings file followed by each copy's context (two lines before, one
    after, current English). The translator fits each copy to its scene; merge --overwrite --no-copies."""
    entries, cells = B.index(), latest_out()
    keys = list(entries)
    pos = {k: n for n, k in enumerate(keys)}
    want = set(jps)
    ids = [i for i in keys if entries[i].get("en") and B.shown(entries[i]["jp"]) in want]
    if not ids:
        return print("no lines match")
    ctx = []
    for i in ids:
        f, k = i.split("@")[0], pos[i]
        ctx.append(f"\n### {i}")
        for j in keys[max(0, k - 2):k + 2]:
            if j.split("@")[0] == f:
                e = entries[j]
                ctx.append(f"{'>>' if j == i else '  '} {B.speaker(e)[:24]} | {B.shown(e['jp'])} | "
                           f"{current(e, cells.get(j))}")
    n = max(int(p.stem[1:]) for p in B.existing()) + 1
    name = f"b{n:03d}"
    head = Path(findings_path).read_text(encoding="utf-8")
    write_batch(name, ids, head + "\n\n## Each copy in its scene (`>>` = the line in this batch)\n" +
                "\n".join(ctx) + "\n", entries, cells)
    print(f"{name}: {len(ids)} lines; dispatch it, then merge {name} --overwrite --no-copies")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["prep", "sweep", "rename", "stutter", "fix", "copies", "dispatch"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--field", default="en", choices=["en", "jp", "id"])
    ap.add_argument("--ids", help="sweep: only ids matching this regex")
    a = ap.parse_args()
    if a.cmd == "prep":
        return prep(set(a.names))
    if a.cmd == "sweep":
        return sweep(*a.names, a.field, a.ids)
    if a.cmd == "rename":
        return rename(a.names)
    if a.cmd == "stutter":
        return stutter()
    if a.cmd == "fix":
        return fix(*a.names)
    if a.cmd == "copies":
        return copies(a.names[0], a.names[1:])
    T.REPORTS.mkdir(parents=True, exist_ok=True)
    T.agent_file()
    todo = [b for b in a.names if not T.passes(b)]
    print(f"{len(todo)} fix batches, {a.jobs} at a time", flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        ok = sum(pool.map(lambda b: run(b, a.model), todo))
    print(f"ALL DONE: {ok}/{len(todo)} passing")
    return 0 if ok == len(todo) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
