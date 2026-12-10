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


def cmd_targets(_):
    """work/qa/cover/targets.txt for tools/lua/probe_walk.lua: per built EVE `F <sig> <name>`, then the file offsets
    of its op-85 starts (`85 1F lo hi 00`), as many as the file has lines (else the file is left out)."""
    import re
    import build
    import eve as _eve
    out, bad, sigs = [], [], {}
    for disc in (1, 2, 3):
        for rel, data in sorted(insert.eve_patches(disc, lambda d: build.unpack(d) / "tree").items()):
            name = rel.replace("\\", "/")
            if name in sigs.values():
                continue
            doc = next(d for d in insert.eve_docs() if any(c.endswith(name) for c in d["copies"]))
            want = sum(1 for e in doc["lines"] if e["kind"] == "line")
            offs = [m.start() for m in re.finditer(rb"\x85\x1F..\x00", data, re.S)]
            s = sig(data)   # EVENT1/EVENT2 copies can share it: the probe checks every target of each candidate
            if len(offs) != want:
                bad.append(f"{name}: {len(offs)} matches, {want} lines")
                continue
            sigs[name + "#"] = name
            out.append(f"F {s:08X} {name}\n" + "".join(f"{o:X}\n" for o in offs))
    _ = _eve
    (COVER / "targets.txt").write_text("".join(out), encoding="utf-8")
    print(f"{len(sigs)} files -> {COVER / 'targets.txt'}; left out: {len(bad)}")
    for b in bad:
        print("  ", b)


def cmd_strings(_):
    COVER.mkdir(parents=True, exist_ok=True)
    rows = list(line_keys())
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
    p = sub.add_parser("report")
    p.add_argument("--list", action="store_true")
    p.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
