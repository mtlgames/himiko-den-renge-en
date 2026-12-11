"""Text coverage of event lines (phase 8 gate; references/emulator-qa.md §Text coverage, docs/re/flow.md).

    python -X utf8 tools/cover.py strings              # work/qa/cover/strings.tsv: id <TAB> key, from the build's bytes
    python -X utf8 tools/debug/warp.py SCENE.. --build --root cover --probe tools/lua/probe_cover.lua --jobs 3
    python -X utf8 tools/cover.py report [--list]      # textcover.py over work/qa/cover, waivers docs/text_unshown.tsv
    python -X utf8 tools/cover.py files                # shown / total per EVE file (which scenes to add or extend)

Key = h*31 + byte mod 2^32 over the bytes the reader copies into its line buffer (tools/insert.eve_line_bytes, the
same bytes the build writes to the bank), so it does not depend on where the bank put the line. The probe
tools/lua/probe_cover.lua hashes the two reader buffers every frame and logs `TEXT <key>`. Lines with identical
bytes share a key: showing one shows them all (same text, same box). Choice (op 87/C0) and printf entries are not
in the line buffers; they are listed by `report --list` under their own heading, not in strings.tsv.
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import eve  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

COVER = ROOT / "work/qa/cover"
STRINGS = COVER / "strings.tsv"
WAIVE = ROOT / "docs/text_unshown.tsv"


def key(b: bytes) -> int:
    h = 0
    for c in b:
        if c == 0:
            break
        h = (h * 31 + c) % 4294967296
    return h


def line_keys():
    """(id, file, key) for every op-85 line, from the original EVE bytes and the script's en, as the build does."""
    import build
    for doc in insert.eve_docs():
        first = doc["copies"][0]
        disc, rel = first.split("/", 1)
        data = (build.unpack(int(disc[4:])) / "tree" / rel).read_bytes()
        entries = {e["id"].split("@", 1)[1]: e for e in doc["lines"]}
        for o in eve.parse(data, eve.dialect_for(doc["file"])):
            if o.text:
                at, raw = o.text
                e = entries[f"{o.off:05X}"]
                yield e["id"], doc["file"], key(insert.eve_line_bytes(e, raw, "normal", {}))


def sig(b: bytes) -> int:
    """Hash of a built EVE's first 64 bytes: how probe_walk.lua tells the loaded file apart."""
    h = 0
    for c in b[:64]:
        h = (h * 31 + c) % 4294967296
    return h


def built_eves():
    """(doc, copy names, built bytes, {original op offset: built offset}) per EVE doc, as the normal build makes it."""
    import build
    for doc in insert.eve_docs():
        first = doc["copies"][0]
        disc, rel = first.split("/", 1)
        data = (build.unpack(int(disc[4:])) / "tree" / rel).read_bytes()
        entries = {e["id"].split("@", 1)[1]: e for e in doc["lines"]}
        info = {}
        new = insert.rebuild_eve(data, eve.dialect_for(doc["file"]), entries, "normal", {}, doc["file"], info)
        yield doc, data, new, info["newpos"]


def choice_ops(doc, data, new, newpos):
    """[(ids, start, end, key)] for each choice op (87, C0) of a doc, at its offsets in the built file. key = the
    h*31 hash over the built op's bytes (no NUL stop): probe_walk.lua logs it when the interpreter's script pointer
    rests at the op's end, i.e. the handler ran and opened the box (the pointer waits there for the pick)."""
    by_site = {}
    for e in doc["lines"]:
        if e["kind"] == "choice":
            by_site.setdefault(e["id"].split("@", 1)[1].split(".")[0], []).append(e["id"])
    out = []
    for o in eve.parse(data, eve.dialect_for(doc["file"])):
        ids = by_site.get(f"{o.off:05X}")
        if ids and o.code in (0x87, 0xC0):
            s, t = newpos[o.off], newpos[o.end]
            h = 0
            for c in new[s:t]:
                h = (h * 31 + c) % 4294967296
            out.append((ids, s, t, h))
    return out


def cmd_targets(_):
    """work/qa/cover/targets.txt for tools/lua/probe_walk.lua: per built EVE `F <sig> <name>`, then the file offsets
    of its op-85 starts (`85 1F lo hi 00`), as many as the file has lines (else the file is left out), and its choice
    ops as `C <start> <end> <key>` (choice_ops)."""
    import re
    out, bad, names = [], [], set()
    for doc, data, new, newpos in built_eves():
        want = sum(1 for e in doc["lines"] if e["kind"] == "line")
        offs = [m.start() for m in re.finditer(rb"\x85\x1F..\x00", new, re.S)]
        if len(offs) != want:
            bad.append(f"{doc['file']}: {len(offs)} matches, {want} lines")
            continue
        ch = choice_ops(doc, data, new, newpos)
        body = "".join(f"{o:X}\n" for o in offs) + "".join(f"C {s:X} {t:X} {k:08X}\n" for _, s, t, k in ch)
        # one block per copy path (same bytes); EVENT1/EVENT2 copies can share a sig: the probe checks every target
        # of each candidate
        for c in doc["copies"]:
            name = c.split("/", 1)[1].replace("\\", "/")
            if name not in names:
                names.add(name)
                out.append(f"F {sig(new):08X} {name}\n" + body)
    n = len(names)
    (COVER / "targets.txt").write_text("".join(out), encoding="utf-8")
    print(f"{n} files -> {COVER / 'targets.txt'}; left out: {len(bad)}")
    for b in bad:
        print("  ", b)


def choice_keys():
    """(id, file, key) for every choice entry (an op C0's three entries share their op's key)."""
    for doc, data, new, newpos in built_eves():
        for ids, _, _, k in choice_ops(doc, data, new, newpos):
            for i in ids:
                yield i, doc["file"], k


def cmd_strings(_):
    COVER.mkdir(parents=True, exist_ok=True)
    rows = list(line_keys()) + list(choice_keys())
    STRINGS.write_text("".join(f"{i}\t{k:08X}\n" for i, _, k in rows), encoding="utf-8")
    dup = sum(n - 1 for n in Counter(k for _, _, k in rows).values() if n > 1)
    print(f"{len(rows)} lines -> {STRINGS} ({dup} share a key with an earlier line)")


def shown():
    import re
    out = set()
    for log in COVER.glob("**/log.txt"):
        out.update(int(a, 16) for a in re.findall(r"^TEXT ([0-9A-Fa-f]+)", log.read_text(encoding="utf-8", errors="replace"), re.M))
    return out


def cmd_files(_):
    seen = shown()
    tot, hit = Counter(), Counter()
    for i, k in (r.split("\t") for r in STRINGS.read_text(encoding="utf-8").splitlines()):
        f = i.split("@")[0]
        tot[f] += 1
        hit[f] += int(k, 16) in seen
    for f in sorted(tot):
        print(f"{f}\t{hit[f]}/{tot[f]}")
    print(f"total\t{sum(hit.values())}/{sum(tot.values())}")


SEEN = COVER / "seen.txt"


def cmd_seen(_):
    """work/qa/cover/seen.txt: every key some run's log.txt shows, for probe_walk.lua's SEEN."""
    s = shown()
    SEEN.write_text("".join(f"{k:08X}\n" for k in sorted(s)), encoding="utf-8")
    print(f"{len(s)} keys -> {SEEN}")
    return s


def walk_plan(seen):
    """[(file, scene, unseen keys)] for every EVE file with unseen lines that has a scene and walker targets."""
    import csv
    scenes = list(csv.DictReader((ROOT / "tools/debug/scenes.tsv").open(encoding="utf-8"), delimiter="\t"))
    targets = {ln.split()[2].rsplit(".", 1)[0] for ln in (COVER / "targets.txt").read_text(encoding="utf-8").splitlines()
               if ln.startswith("F ")}
    keys = {}
    for i, k in (r.split("\t") for r in STRINGS.read_text(encoding="utf-8").splitlines()):
        keys.setdefault(i.split("@")[0], set()).add(int(k, 16))
    out = []
    for f, ks in keys.items():
        un = ks - seen
        if not un:
            continue
        folder, stem = f.split("/")
        sc = [r for r in scenes if r["eve"] == stem and f"EVENT{r['folder']}" == folder]
        if f not in targets or not sc:
            out.append((f, None, un))
            continue
        sc.sort(key=lambda r: not r["scene"].startswith(stem.lower()))   # zmap1_0, not tact_tut_menu
        out.append((f, sc[0], un))
    return out


# Per-file POKE for the walker where the scene's own start shows nothing: FIE_C_nn talks at the scenes' turn 5 end at
# once when the file has no turn-5 talk (tools/debug/evevars.py), the map goes idle and the walker's jumps never run;
# turn 4 starts a talk in every FIE_C file. (Turn 6 of FIE_C_07 hands over to CHR_07 under EVENT.BIN instead.)
WALK_POKE = {f"EVENT{d}/FIE_C_{n}": "v3.1=4" for d in (1, 2) for n in ("07", "09", "11", "12")}
# FIE_C_10's first ops (`97 00` at every turn tried) hand over to CHR_10 under EVENT.BIN 4 frames after the load
# (0x800D121D = 3, the 20 lines are CHR_10's): the walker must jump before that, on the frame after it recognises
# the file (WALK_EARLY, probe_walk EARLY; session 66). N3's first op returns to the map unless v0.94 == 1.
WALK_POKE |= {f"EVENT{d}/FIE_C_10": "v3.1=4" for d in (1, 2)}
WALK_POKE |= {f"EVENT{d}/N3": "v0.94=1" for d in (1, 2)}
WALK_EARLY = {f"EVENT{d}/FIE_C_10": 1 for d in (1, 2)}
# EVENT2 C_14/C_15 (disc 3) also end before their first line when walked late; EARLY=1 walks all 33.
WALK_EARLY |= {"EVENT2/C_14": 1, "EVENT2/C_15": 1}


def cmd_walk(a):
    """Run probe_walk.lua once per EVE file with unseen lines, `--jobs` at a time, until `--budget` frames are
    started; a file whose output dir walk_<file> already exists is skipped (re-run `walk` after a batch)."""
    import concurrent.futures as cf
    seen = cmd_seen(None)
    # OMAKE_nn replays CHR_nn over a CG, where op-C0 plates never draw: let the CHR_ run claim their shared keys
    plan = sorted(walk_plan(seen), key=lambda p: (p[0].startswith("EVENT0/OMAKE_"), p[0]))
    todo, frames, claimed = [], 0, set()
    for f, sc, un in plan:
        name = "walk_" + f.replace("/", "_")
        if a.only and f not in a.only:
            continue
        if sc is None:
            print(f"  no scene/targets: {f} ({len(un)} unseen)")
            continue
        if (COVER / name).exists() and a.again:
            r = 1
            while (COVER / f"{name}.r{r}").exists():
                r += 1
            name = f"{name}.r{r}"   # a further run beside the old ones: SEEN/SKIP start it past what they did
        elif (COVER / name).exists() and not a.redo:
            continue
        if len(un & claimed) * 2 > len(un):
            continue   # mostly the same lines as a file already in this batch (EVENT1/EVENT2 copies)
        n = int(sc["frames"]) + a.per_line * len(un)
        if todo and frames + n > a.budget:
            break
        todo.append((f, sc["scene"], name, n, len(un)))
        frames += n
        claimed |= un
    print(f"{len(todo)} runs, {frames} frames")
    for t in todo:
        print("  ", *t)
    if a.dry:
        return 0
    tg, sn = (COVER / "targets.txt").as_posix(), SEEN.as_posix()
    # keys whose jump hung the interpreter in an earlier walk (probe_walk.lua WALKSTUCK): the next runs skip them
    stuck = sorted({ln.split()[2] for log in COVER.glob("walk_*/log.txt")
                    for ln in log.read_text(encoding="utf-8", errors="replace").splitlines()
                    if ln.startswith("WALKSTUCK ")})
    sk = COVER / "skip.txt"
    sk.write_text("".join(k + "\n" for k in stuck), encoding="utf-8")
    print(f"{len(stuck)} stuck keys skipped")

    def run(t):
        f, scene, name, n, _ = t
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug/warp.py"), scene, "--build", "--root", "cover",
               "--as", name, "--probe", "tools/lua/probe_walk.lua", "--var", f"TARGETS='{tg}'", "--var",
               f"SEEN='{sn}'", "--var", f"SKIP='{sk.as_posix()}'", "--frames", str(n), "--shot-every", "3000"]
        if f in WALK_POKE:
            cmd += ["--var", f"POKE='{WALK_POKE[f]}'"]   # after the scene's own POKE: this one wins
        if f in WALK_EARLY:
            cmd += ["--var", f"EARLY={WALK_EARLY[f]}"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return f, r.returncode

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for f, rc in ex.map(run, todo):
            print(f"{f}\texit {rc}", flush=True)
    return 0


def cmd_walks(_):
    """One line per walk_* run: new keys logged, jumps, whether the file was recognised and walked to its end."""
    import re
    for d in sorted(p for p in COVER.glob("walk_*") if p.is_dir()):
        log = d / "log.txt"
        if not log.is_file():
            print(f"{d.name}\tno log")
            continue
        t = log.read_text(encoding="utf-8", errors="replace")
        end = re.search(r"^WALKEND \S+ f(\d+)", t, re.M)
        last = re.findall(r"^WALK \S+ (\d+/\d+)", t, re.M)
        fin = re.search(r"^final frame (\d+)", t, re.M)
        print(f"{d.name}\ttext {len(re.findall(r'^TEXT ', t, re.M))}\tjumps {len(last)}"
              f"\t{'file' if 'WALKFILE' in t else 'NOFILE'}\t{'end f' + end.group(1) if end else 'last ' + (last[-1] if last else '-')}"
              f"\t{'final ' + fin.group(1) if fin else 'NO FINAL'}")


def cmd_report(a):
    args = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/textcover.py"), str(COVER), str(STRINGS)]
    if WAIVE.is_file():
        args += ["--waive", str(WAIVE)]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    lines = r.stdout.splitlines()
    if a.list:
        print("\n".join(lines))
    else:
        print("\n".join(lines[-1:]))
    return r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("strings").set_defaults(fn=cmd_strings)
    sub.add_parser("files").set_defaults(fn=cmd_files)
    sub.add_parser("targets").set_defaults(fn=cmd_targets)
    sub.add_parser("seen").set_defaults(fn=lambda a: cmd_seen(a) and 0)
    sub.add_parser("walks").set_defaults(fn=cmd_walks)
    p = sub.add_parser("walk")
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--budget", type=int, default=450000, help="frames started per batch")
    p.add_argument("--per-line", type=int, default=90)
    p.add_argument("--dry", action="store_true")
    p.add_argument("--redo", action="store_true", help="also files that already have a walk_ dir")
    p.add_argument("--again", action="store_true", help="run files that have a walk_ dir again, into walk_<file>.rN")
    p.add_argument("--only", nargs="+", metavar="FILE", help="only these EVE files, e.g. EVENT1/N3 (one run at a "
                   "time when host memory is low)")
    p.set_defaults(fn=cmd_walk)
    p = sub.add_parser("report")
    p.add_argument("--list", action="store_true")
    p.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
