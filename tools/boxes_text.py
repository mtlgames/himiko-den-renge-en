"""Text by box for the width gate ($SKILL/scripts/boxes.py) and the string-read probe (tools/lua/probe_strings.lua).

    python -X utf8 tools/boxes_text.py starts            # work/qa/strings_starts.txt for probe_strings.lua
    python -X utf8 tools/boxes_text.py groups LOGDIR..   # read probe logs -> docs/bin_groups.tsv (keeps hand rows;
                                                         # --fresh drops the earlier probe rows)
    python -X utf8 tools/boxes_text.py text              # work/qa/boxes_text.tsv: id, group, jp, en (every string)
    python -X utf8 tools/boxes_text.py check             # text, then boxes.py on it with docs/boxes.tsv

Groups (docs/boxes.tsv rows): event lines -> `event` (window 2, 32 cells x 3 rows, wraps by itself), choices ->
`choice` (op 87, one row per option) or `choice_plate` (op C0, ids `.0 .1 .2`), printf left out (op F5 prints to the TTY, never drawn); script/bin strings take their group from docs/bin_groups.tsv (id, group, how: the
probe's reading code `pc/ra`, or `hand` with a reason). A bin string with no row is in group `bin:unseen`, which has
no box row, so boxes.py fails until every string is seen or waived.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402
import batches  # noqa: E402

QA = ROOT / "work/qa"
GROUPS = ROOT / "docs/bin_groups.tsv"
BOXES = ROOT / "docs/boxes.tsv"


def bin_entries():
    for name, doc in insert.bin_docs():
        for e in doc["lines"]:
            if e.get("status") != "unused":
                yield name, e


def cmd_starts(_):
    addrs = sorted({int(e["id"].split("@")[1], 16) for _, e in bin_entries()})
    # tight ranges (only the string starts matter): a wide one also takes in code and tables read every frame, and
    # each read costs a Lua callback
    clusters, lo, hi = [], addrs[0], addrs[0]
    for a in addrs[1:]:
        if a - hi > 0x10:
            clusters.append((lo, hi + 1))
            lo = a
        hi = a
    clusters.append((lo, hi + 1))
    out = QA / "strings_starts.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"R {lo:08X} {hi:08X}" for lo, hi in clusters]
    lines += [" ".join(f"{a:08X}" for a in addrs[i:i + 16]) for i in range(0, len(addrs), 16)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{out}: {len(addrs)} starts in {len(clusters)} ranges")


def marker_heads():
    """{addr: [(id, first bytes)]}: what a marker build holds at each string start, per binary. The overlays share
    load addresses, so a read at an address belongs to the string whose marker bytes are in RAM then; a tail the
    linker shared holds the middle of its parent's marker (insert.bin_patches skips it the same way)."""
    out = {}
    for name, doc in insert.bin_docs():
        mem, written_to = {}, -1
        for k, e in enumerate(doc["lines"]):
            a = int(e["id"].split("@")[1], 16)
            if e.get("status") == "unused" or a < written_to:
                continue
            new = insert.codec.sjis_encode(insert.bin_marker(e, f"{insert.BIN_TAG[name]}{k}"))
            for i, b in enumerate(new + bytes(e["max"] - len(new))):
                mem[a + i] = b
            written_to = a + e["max"]
        for e in doc["lines"]:
            if e.get("status") != "unused":
                a = int(e["id"].split("@")[1], 16)
                known = []
                while len(known) < 6 and a + len(known) in mem:   # past the string's room: not the build's bytes
                    known.append(mem[a + len(known)])
                out.setdefault(a, []).append((e["id"], bytes(known)))
    return out


def code_words():
    """{binary: (base, file_offset, bytes)} of disc 1's EXE and overlays (code is in place in every build)."""
    out = {}
    for name, doc in insert.bin_docs():
        rel = insert.EXE_NAME[1] if name == "EXE" else insert.BIN_FILES[name]
        tree = ROOT / "work/build/disc1/tree"
        if (tree / rel).exists():
            out[name] = (int(doc["base"], 16), int(doc["file_offset"], 16), (tree / rel).read_bytes())
    return out


def code_owner(addr, call, words):
    """`BIN:ADDR` for a return address: the binary whose instruction word at ADDR-8 is `call` (the overlays load at
    the same addresses), `?:ADDR` when none or several match or the log has no word."""
    owners = []
    for name, (base, foff, data) in words.items():
        o = int(addr, 16) - 8 - base + foff
        if call and foff <= o <= len(data) - 4 and data[o:o + 4] == int(call, 16).to_bytes(4, "little"):
            owners.append(name)
    return f"{owners[0] if len(owners) == 1 else '?'}:{addr}"


def word_at(words, name, a):
    base, foff, data = words[name]
    o = a - base + foff
    return int.from_bytes(data[o:o + 4], "little") if foff <= o <= len(data) - 4 else None


def jal_target(w, a):
    return ((a + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2) if w is not None and w >> 26 == 3 else None


def printf_stubs(words):
    """Addresses of the EXE's BIOS printf stub (li t2,0xA0; jr t2; li t1,0x3F): what it prints goes to the TTY."""
    base, foff, data = words["EXE"]
    return {a for a in range(base, base + len(data) - foff - 8, 4)
            if [word_at(words, "EXE", a + k) for k in (0, 4, 8)] == [0x240A00A0, 0x01400008, 0x2409003F]}


# printf-only callees besides the BIOS stub (docs/bin_callers.tsv `tty` rows say how each was found)
TTY_FUNCS = {("TACT", 0x800ADDD0)}   # TACT debug printf: sprintf, then BIOS printf A0:3F


def writes_a0(w):
    op = w >> 26
    if op == 0:
        return (w >> 11) & 31 == 4
    return (0x08 <= op <= 0x0F or 0x20 <= op <= 0x26) and (w >> 16) & 31 == 4


def lui_consumer(words, name, ref):
    """The function a lui/addiu ref's string goes to as its first argument: the low half must load a0 and the next
    jal (12 instructions on) must come before anything else writes a0, its delay slot included. None otherwise (the
    address goes to another argument, a store, a table)."""
    lo = int(ref.split("+")[-1], 16)
    w = word_at(words, name, lo)
    if w is None or (w >> 16) & 31 != 4 or w >> 26 not in (0x09, 0x0D):
        return None
    t = jal_target(word_at(words, name, lo - 4), lo - 4)
    if t:   # the low half sits in a jal's delay slot: a0 is that call's argument
        return t
    for k in range(4, 48, 4):
        w = word_at(words, name, lo + k)
        t = jal_target(w, lo + k)
        if t:
            slot = word_at(words, name, lo + k + 4)
            return None if slot is None or writes_a0(slot) else t
        if w is None or writes_a0(w):
            return None
    return None


def tty_only(e, name, words, stubs):
    """True when every code ref of the string hands it straight to a printf (BIOS A0:3F stub or TTY_FUNCS) and no
    pointer table holds it: printed to the TTY, never drawn."""
    refs = [r.split("@") for r in e.get("refs", [])]
    if not refs:
        return False
    for kind, at in refs:
        owner = name
        if kind.startswith("exe:"):
            owner, kind = "EXE", kind[4:]
        if kind != "lui" or owner not in words:
            return False
        t = lui_consumer(words, owner, at)
        if not (t in stubs or (owner, t) in TTY_FUNCS or ("EXE", t) in TTY_FUNCS):
            return False
    return True


def read_logs(dirs):
    """[(id, ra, scene, backtrace)] from probe_strings.lua TEXT lines in each LOGDIR/**/log.txt (a marker build's
    run): a read counts for the string whose marker bytes (marker_heads) match the bytes logged, so another overlay's
    string at the same address or a stray read of the Japanese build is never credited. ra and the backtrace (the
    probe's `bt=` return addresses, outermost last) as `BIN:ADDR` (code_owner)."""
    heads, words = marker_heads(), code_words()
    out = []
    for d in dirs:
        for log in sorted(Path(d).rglob("log.txt")):
            for ln in log.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"TEXT ([0-9A-F]{8}) pc=([0-9A-F]{8}) ra=([0-9A-F]{8}) f\d+ ([0-9A-F]*)"
                             r"(?: bt=([0-9A-F,:]*))?(?: call=([0-9A-F]{8}))?", ln)
                if not m:
                    continue
                addr, head = int(m.group(1), 16), bytes.fromhex(m.group(4))
                cands = [eid for eid, want in heads.get(addr, []) if want and head[:len(want)] == want[:len(head)]]
                if len(cands) != 1:
                    continue
                ra = code_owner(m.group(3), m.group(6), words)
                bt = tuple(code_owner(*(x.split(":") + [None])[:2], words) for x in (m.group(5) or "").split(",") if x)
                out.append((cands[0], ra, log.parent.name, bt))
    return out


def caller_key(ra, bt, names):
    """The code a read stands for (`BIN:ADDR` keys): ra, or, when docs/bin_callers.tsv names ra `up` (a wrapper
    around the draw routine, sprintf's %s copy), `ra>X` with X the first backtrace entry that is neither ra nor `up`
    (`ra>?` with no backtrace: a log from before the probe had one)."""
    if names.get(ra) != "up":
        return ra
    return f"{ra}>" + next((b for b in bt if b != ra and names.get(b) != "up"), "?")


def load_groups():
    """{id: [group, ...]} from docs/bin_groups.tsv."""
    out = {}
    if GROUPS.exists():
        for ln in GROUPS.read_text(encoding="utf-8").splitlines():
            if ln and not ln.startswith("#"):
                eid, group = ln.split("\t")[:2]
                if group not in out.setdefault(eid, []):   # one TEXT row per box, however many callers drew it
                    out[eid].append(group)
    return out


RANGES = ROOT / "docs/bin_ranges.tsv"
# groups never drawn in the shipping game: left out of the width gate (still written by the marker build, so a
# marker tour shows any that turn out to be drawn)
NOT_DRAWN = {"tty", "debug", "nontext"}


def hand_ranges():
    """{binary: [(lo, hi, [group, ...], reason)]} from docs/bin_ranges.tsv (BIN lo hi groups reason; groups
    comma-separated, first matching range wins)."""
    out = {}
    if RANGES.exists():
        for ln in RANGES.read_text(encoding="utf-8").splitlines():
            if ln.strip() and not ln.startswith("#"):
                name, lo, hi, groups, reason = ln.split("\t")[:5]
                out.setdefault(name, []).append((int(lo, 16), int(hi, 16), groups.split(","), reason))
    return out


def ptr_tables(min_len=3, max_stride=0x10, positional=False):
    """[[id, ...]]: runs of pointer words (`ptr@` refs) in one binary at a constant stride (a pointer array, or one
    field of an array of records): the strings of one table are drawn by the same code, so a probed member stands
    for the rest. positional: one id per pointer word, repeats kept (record fields stay in phase)."""
    out = []
    for name, doc in insert.bin_docs():
        ptrs = sorted((int(r.split("@")[1], 16), e["id"]) for e in doc["lines"] if e.get("status") != "unused"
                      for r in e.get("refs", []) if r.startswith("ptr@"))
        i = 0
        while i < len(ptrs) - 1:
            stride = ptrs[i + 1][0] - ptrs[i][0]
            j = i + 1
            if 4 <= stride <= max_stride:
                while j + 1 < len(ptrs) and ptrs[j + 1][0] - ptrs[j][0] == stride:
                    j += 1
            if j - i + 1 >= min_len and 4 <= stride <= max_stride:
                run = [eid for _, eid in ptrs[i:j + 1]]
                out.append(run if positional else list(dict.fromkeys(run)))
                i = j + 1
            else:
                i += 1
    return out


POOL_GAP = 0x60   # pointed-to strings further apart than this start a new array (see nearest_seeds)


def segments(table):
    """[[index, ...]]: a table cut where the strings its words point to jump in the string pool (ids are BIN@ADDR):
    one array's strings sit packed together, the next array's elsewhere."""
    addr = [int(eid.split("@")[1], 16) for eid in table]
    out = [[0]] if table else []
    for i in range(1, len(table)):
        if abs(addr[i] - addr[i - 1]) > POOL_GAP:
            out.append([])
        out[-1].append(i)
    return out


def nearest_seeds(table, probed):
    """{unseen id: [seed id, ...]}: each unseen member of a table takes the probed member(s) nearest to it by index
    (both on a tie), looking first in its own segment (segments) and, when that has none, in the whole table.
    A run of pointer words often holds several arrays back to back (grade letters, then weapon names, in one
    120-word run), so taking every seed's groups mixed boxes."""
    out = {}
    every = [i for i, eid in enumerate(table) if eid in probed]
    if not every:
        return out
    segs = segments(table)
    seeded = [[i for i in seg if i in every] for seg in segs]
    seeded = [(own, period(own, lambda s: sorted(probed[table[s]]))) for own in seeded if own]
    for seg in segs:
        # its own seeds, else the nearest seeded segment's, with that array's record period
        seeds, p = min(seeded, key=lambda sp: min(abs(i - s) for i in seg for s in sp[0]))
        for i in seg:
            if table[i] in probed:
                continue
            near = [s for s in seeds if (s - i) % p == 0] or seeds
            d = min(abs(i - s) for s in near)
            got = out.setdefault(table[i], [])   # a string several words point to: every position's seeds
            got += [table[s] for s in near if abs(i - s) == d and table[s] not in got]
    return out


def period(seeds, groups_of):
    """1, or the record length (2..4) of a table of interleaved fields (name, description, name, ...): the smallest
    p for which seeds p apart always share their groups, tried only when the seeds disagree."""
    def agrees(p):
        by = {}
        return all(by.setdefault(s % p, groups_of(s)) == groups_of(s) for s in seeds)
    if agrees(1):
        return 1
    return next((p for p in (2, 3, 4) if agrees(p) and len({s % p for s in seeds}) == p), 1)


def cmd_groups(a):
    """Add a row per (id, drawing caller) seen in the logs; groups named by docs/bin_callers.tsv (ra -> group).
    Then every unseen member of a pointer table (ptr_tables) with a probed member takes that member's groups
    (how = table:<seed id>)."""
    names = {}
    callers = ROOT / "docs/bin_callers.tsv"
    if callers.exists():
        for ln in callers.read_text(encoding="utf-8").splitlines():
            if ln and not ln.startswith("#"):
                ra, group = ln.split("\t")[:2]
                names[ra] = group
    rows = {}
    if GROUPS.exists():
        for ln in GROUPS.read_text(encoding="utf-8").splitlines():
            if ln and not ln.startswith("#"):
                c = ln.split("\t")
                if c[2] == "hand" or not (a.fresh or c[2].startswith(("table:", "static:", "range:"))):   # re-derived
                    rows[(c[0], c[2])] = c
    for eid, ra, scene, bt in read_logs(a.logdir):
        ra = caller_key(ra, bt, names)
        if names.get(ra) == "skip":
            continue
        key = (eid, f"ra={ra}")
        group = names.get(ra, f"ra:{ra}")
        if key not in rows or rows[key][1].startswith("ra:"):
            rows[key] = [eid, group, f"ra={ra}", scene]
    probed = {}
    for (eid, how), r in rows.items():
        if how.startswith("ra=") and r[1] != "skip":
            probed.setdefault(eid, {}).setdefault(r[1], r)
    hand = {r[0] for r in rows.values() if r[2] == "hand"}   # a hand row is the last word on its string
    for key in [k for k, r in rows.items() if r[0] in hand and r[2] != "hand"]:
        del rows[key]   # its probe rows still seeded `probed` above (tables), but no longer group the string
    for table in ptr_tables(positional=True):
        for eid, seeds in nearest_seeds(table, probed).items():
            if eid in hand:
                continue
            for seed in seeds:   # one row per (string, group): the first seed in that group names it
                for group, r in probed[seed].items():
                    rows.setdefault((eid, f"table:{group}"), [eid, group, f"table:{seed}", r[3]])
    words = code_words()
    stubs = printf_stubs(words)
    have = {r[0] for r in rows.values()}
    for name, e in bin_entries():
        if e["id"] not in have and tty_only(e, name, words, stubs):
            rows[(e["id"], "static:tty")] = [e["id"], "tty", "static:tty", "every code ref is a printf argument"]
    have = {r[0] for r in rows.values()}
    ranges = hand_ranges()
    for name, e in bin_entries():   # hand ranges fill only strings not probed, in no probed table, not tty
        if e["id"] not in have:
            for lo, hi, groups, reason in ranges.get(name, []):
                if lo <= int(e["id"].split("@")[1], 16) <= hi:
                    for g in groups:
                        rows[(e["id"], f"range:{g}")] = [e["id"], g, f"range:{lo:08X}", reason]
                    break
    head =("# id\tgroup\thow\tscene (tools/boxes_text.py groups: probe_strings.lua reads; hand rows: how = hand, "
            "reason in scene)\n")
    GROUPS.write_text(head + "".join("\t".join(r) + "\n" for _, r in sorted(rows.items())), encoding="utf-8")
    print(f"{GROUPS}: {len(rows)} rows, {len({r[0] for r in rows.values()})} strings")


def text_rows():
    rows = []
    for p in sorted((insert.SCRIPT / "eve").rglob("*.json")):
        for e in json.loads(p.read_text(encoding="utf-8"))["lines"]:
            if e.get("kind") == "printf":   # op F5 = printf to the TTY (debug), never drawn: docs/re/engine.md
                continue
            group = "choice" if e.get("kind") == "choice" else "event"
            if group == "choice" and re.search(r"\.\d$", e["id"]):
                # op C0: one option per entry (`.0 .1 .2`), drawn on fixed-width plates (docs/boxes.tsv)
                rows.append((e["id"], "choice_plate", e["jp"], e.get("en", "")))
                continue
            for k, jp in enumerate(e["jp"].split("\n") if group == "choice" else [e["jp"]]):
                en = e.get("en", "").split("\n")[k] if group == "choice" and e.get("en") else e.get("en", "")
                rows.append((e["id"] + (f"#opt{k}" if group == "choice" else ""), group, eve_drawn(jp),
                             eve_drawn(en)))
    groups = load_groups()
    for _, e in bin_entries():
        # tty (printed to the TTY only, like op F5), debug, nontext: never drawn (NOT_DRAWN)
        drawn = [g for g in groups.get(e["id"], ["bin:unseen"]) if g not in NOT_DRAWN]
        for k, g in enumerate(drawn):
            # English %s at its longest value (docs/bin_vars.tsv); batches.py's lint reports a missing row
            en = e.get("en", "")
            try:
                en = batches.with_vars(e["id"], en)
            except KeyError:
                pass
            rows.append((e["id"] + (f"#{k + 1}" if k else ""), g, as_drawn(e["jp"]), as_drawn(en)))
    return rows


def as_drawn(s):
    """A bin string laid out as the boxes draw it, for boxes.py's cell count: `{0A}` breaks the line (equipment
    descriptions, TACT messages), a pad-button icon `{10}`-`{13}` takes one full-width cell, `{wait}` (0x15, wait
    for a button) takes none."""
    return re.sub(r"\{1[0-3]\}", "＊", s.replace("{0A}", "\n").replace("{wait}", ""))


def eve_drawn(s):
    """An event line as the window draws it: `{wait}` (0x15) ends the box, so the next box starts a new row; a
    pad-button icon `{10}`-`{13}` takes one full-width cell; other codes ({09}) draw nothing (as tools/batches.py
    counts them)."""
    s = re.sub(r"\{1[0-3]\}", "＊", s.replace("{wait}", "\n"))
    return re.sub(r"\{[^{}\n]*\}", "", s).rstrip("\n")


def esc(s):
    return s.replace("\t", " ").replace("\n", "\\n")


def cmd_text(_):
    out = QA / "boxes_text.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = text_rows()
    out.write_text("".join("\t".join(esc(c) for c in r) + "\n" for r in rows), encoding="utf-8")
    print(f"{out}: {len(rows)} rows")
    return out


def cmd_tag(a):
    """What a marker on screen is: tag (X269, Z483) -> id, groups, JP, cells as drawn."""
    tags = {}
    for name, doc in insert.bin_docs():
        for k, e in enumerate(doc["lines"]):
            tags[f"{insert.BIN_TAG[name]}{k}"] = e
    groups = load_groups()
    for t in a.tags:
        e = tags.get(t)
        if not e:
            print(f"{t}\t?")
            continue
        jp = as_drawn(e["jp"])
        width = max(sum(2 if ord(c) > 0x7F and not 0xFF61 <= ord(c) <= 0xFF9F else 1 for c in ln)
                    for ln in jp.split("\n"))
        print(f"{t}\t{e['id']}\t{','.join(groups.get(e['id'], ['bin:unseen']))}\t{width} cells\t{jp!r}")


def cmd_check(a):
    out = cmd_text(a)
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True).stdout
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(skill.strip()) / "scripts/boxes.py"), str(out),
                        str(BOXES), "--root", str(ROOT)])
    sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("starts")
    g = sub.add_parser("groups")
    g.add_argument("logdir", nargs="+")
    g.add_argument("--fresh", action="store_true", help="drop the probe rows already in the file (keep hand rows)")
    sub.add_parser("text")
    sub.add_parser("check")
    t = sub.add_parser("tag")
    t.add_argument("tags", nargs="+", help="marker tags read off a marker-build shot (X269 Z483 ...)")
    a = ap.parse_args()
    {"starts": cmd_starts, "groups": cmd_groups, "text": cmd_text, "check": cmd_check, "tag": cmd_tag}[a.cmd](a)


if __name__ == "__main__":
    main()
