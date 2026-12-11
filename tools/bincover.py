"""Text coverage of EXE/overlay strings (script/bin, phase 8 gate beside tools/cover.py's event lines).

    python -X utf8 tools/bincover.py starts    # work/qa/bincover/starts.txt for probe_strings.lua (normal build)
    python -X utf8 tools/debug/warp.py SCENE.. --build --debugger --jobs 1 --root binprobe \
        --probe tools/lua/probe_strings.lua --var "STARTS='<abs>/work/qa/bincover/starts.txt'"
    python -X utf8 tools/bincover.py report [--list] [--groups]   # textcover.py, waivers docs/bin_unshown.tsv

probe_strings.lua logs `TEXT <addr> ... <first 6 bytes>` for each string start a game routine reads. The overlays
load at the same addresses, so a read is credited to a string only when the bytes logged are that string's bytes
in the build the run used: the marker build's marker (boxes_text.marker_heads, the phase-5 probe logs) or the
normal build's English at its built address (insert.bin_patches' relocation plan). Each credited read is written
as `TEXT <key>` (key = the string's index, 0xB0000000 + n) under work/qa/bincover/<run>/log.txt, then the skill's
textcover.py checks every string against those logs and the waivers.
"""
import argparse
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import boxes_text  # noqa: E402
import codec  # noqa: E402
import insert  # noqa: E402
import lzd  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "work/qa/bincover"
STRINGS = OUT / "strings.tsv"
STARTS = OUT / "starts.txt"
WAIVE = ROOT / "docs/bin_unshown.tsv"
# where probe_strings.lua logs live: phase-5 marker tours (warp, probe_logs_s23) and the normal-build tour (binprobe)
LOG_ROOTS = [ROOT / "work/qa/warp", ROOT / "work/qa/probe_logs_s23", ROOT / "work/qa/binprobe"]
HEAD = 6


def entries():
    """[(id, binary)] of every bin string the build writes (status != unused), in script order."""
    return [(e["id"], name) for name, e in boxes_text.bin_entries()]


def normal_heads(disc=1):
    """{addr: [(id, first bytes)]} of the normal build: each string at its built address (relocated or in place),
    the bytes read from the patched file (the original file for a binary the build leaves alone)."""
    tree_of = lambda d: ROOT / f"work/build/disc{d}/tree"  # noqa: E731
    plan = {}
    patched = insert.bin_patches(disc, tree_of, plan=plan)
    out = {}
    for name, doc in insert.bin_docs():
        rel = insert.EXE_NAME[disc] if name == "EXE" else insert.BIN_FILES[name]
        data = patched.get(rel) or (tree_of(disc) / rel).read_bytes()
        if name in insert.LZD_BINS:
            data = lzd.decompress(data)[0]
        base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
        for e in doc["lines"]:
            if e.get("status") == "unused":
                continue
            a = plan.get(e["id"], int(e["id"].split("@")[1], 16))
            want = codec.sjis_encode(e.get("en") or e["jp"])[:HEAD]
            o = a - base + foff
            if name in insert.LZD_BINS and data[o:o + len(want)] != want:
                continue   # TCCMN is rebuilt whole: a string that moved has no known address
            out.setdefault(a, []).append((e["id"], bytes(data[o:o + HEAD])))
    return out


def cmd_starts(_):
    addrs = sorted(normal_heads())
    clusters, lo, hi = [], addrs[0], addrs[0]
    for a in addrs[1:]:
        if a - hi > 0x10:
            clusters.append((lo, hi + 1))
            lo = a
        hi = a
    clusters.append((lo, hi + 1))
    OUT.mkdir(parents=True, exist_ok=True)
    lines = [f"R {lo:08X} {hi:08X}" for lo, hi in clusters]
    lines += [" ".join(f"{a:08X}" for a in addrs[i:i + 16]) for i in range(0, len(addrs), 16)]
    STARTS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{STARTS}: {len(addrs)} starts in {len(clusters)} ranges")


def credit(heads, addr, head):
    cands = {eid for eid, want in heads.get(addr, []) if want and head[:len(want)] == want[:len(head)]}
    return cands.pop() if len(cands) == 1 else None


def credited():
    """{run dir name: {id}} from every probe_strings.lua log under LOG_ROOTS."""
    marker, normal = boxes_text.marker_heads(), normal_heads()
    out = defaultdict(set)
    pat = re.compile(r"^TEXT ([0-9A-F]{8}) pc=\S+ ra=\S+ f\d+ ([0-9A-F]*)", re.M)
    for root in LOG_ROOTS:
        logs = [p for p in root.rglob("*") if p.name == "log.txt" or p.suffix == ".log"] if root.is_dir() else []
        for log in sorted(logs):
            text = log.read_text(encoding="utf-8", errors="replace")
            if "probe_strings:" not in text:
                continue
            run = log.parent.name if log.name == "log.txt" else log.stem
            for a, h in pat.findall(text):
                addr, head = int(a, 16), bytes.fromhex(h)
                eid = credit(marker, addr, head) or credit(normal, addr, head)
                if eid:
                    out[f"{root.name}_{run}"].add(eid)
    # docs/bin_groups.tsv probe rows (how `ra=...`) were written by boxes_text.py groups from probe_strings.lua logs
    # of marker tours (read_logs credits a read the same way as above); some of those logs were overwritten since
    for ln in boxes_text.GROUPS.read_text(encoding="utf-8").splitlines():
        f = ln.split("\t")
        if not ln.startswith("#") and len(f) > 2 and f[2].startswith("ra="):
            out["bin_groups_ra"].add(f[0])
    return out


def group_rows():
    """{id: [(group, how, note)]} from docs/bin_groups.tsv."""
    out = defaultdict(list)
    for ln in boxes_text.GROUPS.read_text(encoding="utf-8").splitlines():
        f = ln.split("\t")
        if ln and not ln.startswith("#"):
            out[f[0]].append((f[1], f[2], f[3] if len(f) > 3 else ""))
    return out


def cmd_waive(_):
    """docs/bin_unshown.tsv from docs/bin_groups.tsv: each string no probe credited, with why it needs no run of its
    own: never drawn (groups tty/debug/nontext), or a member of a table/range/hand group whose box is width-gated by
    boxes.py and whose drawing code a probe saw draw other members (the group's shown count is in the reason)."""
    ids = entries()
    seen = set().union(*credited().values())
    rows = group_rows()
    shown_in = Counter(g for eid in seen for g, _, _ in rows.get(eid, []))
    out, left = [], []
    for eid, _ in ids:
        if eid in seen:
            continue
        rs = rows.get(eid)
        if not rs:
            left.append(eid)
            continue
        groups = sorted({g for g, _, _ in rs})
        _, how, note = rs[0]
        if all(g in boxes_text.NOT_DRAWN for g in groups):
            why = f"never drawn ({'/'.join(groups)}): {how}"
        else:
            shown = ", ".join(f"{g} {shown_in[g]} shown" for g in groups)
            why = f"same box as its group, not run on its own ({shown}; {how})"
        note = note.replace("\t", " ")
        out.append(f"{eid}\t{why}: {note[:160]}\n")
    WAIVE.write_text("".join(out), encoding="utf-8", newline="\n")
    print(f"{WAIVE}: {len(out)} waived, {len(left)} with no docs/bin_groups.tsv row: {' '.join(left[:20])}")
    return 1 if left else 0


def cmd_report(a):
    ids = entries()
    key = {eid: 0xB0000000 + n for n, (eid, _) in enumerate(ids)}
    OUT.mkdir(parents=True, exist_ok=True)
    STRINGS.write_text("".join(f"{eid}\t{key[eid]:08X}\n" for eid, _ in ids), encoding="utf-8")
    runs = credited()
    for d in OUT.glob("*/log.txt"):
        d.unlink()
    for run, got in runs.items():
        (OUT / run).mkdir(exist_ok=True)
        (OUT / run / "log.txt").write_text("".join(f"TEXT {key[e]:08X}\n" for e in sorted(got)), encoding="utf-8")
    seen = set().union(*runs.values()) if runs else set()
    if a.groups:
        groups = boxes_text.load_groups()
        tot, hit = Counter(), Counter()
        for eid, _ in ids:
            for g in groups.get(eid, ["bin:unseen"]):
                tot[g] += 1
                hit[g] += eid in seen
        for g in sorted(tot, key=lambda g: (hit[g] > 0, g)):
            print(f"{g}\t{hit[g]}/{tot[g]}")
    args = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/textcover.py"), str(OUT), str(STRINGS)]
    if WAIVE.is_file():
        args += ["--waive", str(WAIVE)]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    lines = r.stdout.splitlines()
    print("\n".join(lines if a.list else lines[-1:]))
    print(f"shown {len(seen)} / {len(ids)} (runs: {len(runs)})")
    return r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("starts").set_defaults(fn=cmd_starts)
    sub.add_parser("waive").set_defaults(fn=cmd_waive)
    p = sub.add_parser("report")
    p.add_argument("--list", action="store_true")
    p.add_argument("--groups", action="store_true", help="shown / total per docs/bin_groups.tsv group")
    p.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
