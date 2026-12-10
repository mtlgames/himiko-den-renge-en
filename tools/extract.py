"""Extract every Japanese text site to script/*.json, and check the JSON against the discs.

    python -X utf8 tools/extract.py dump [--force]   # write script/eve/**.json and script/bin/*.json (missing only)
    python -X utf8 tools/extract.py check            # roundtrip + coverage + JSON jp == discs; exit 1 on any fail

Sources come from build.unpack(disc)/tree (the same dump the build repacks). Formats: docs/re/eve.md (EVE text),
docs/re/text.md (EXE/overlay strings), codecs in tools/codec.py, JSON layout in docs/text-format.md.

EVE: one JSON per unique script content (OMAKE files repeat on every disc, EVENT1/N2 == EVENT2/N2); `copies` lists
every disc path holding the same bytes. Entries: op 85 dialogue, 87 choice list (options split by new lines), C0
three choices (ids .0 .1 .2), F5 printf format (OMAKE horse race). Every other string argument (file names) must be
plain ASCII: the coverage check fails otherwise.

Binaries (EXE + overlays, identical on all discs): a string is a C string that decodes as Shift-JIS with at least
one Japanese character, at an address code references (pointer word or lui/addiu pair, tools/strrefs.py rules) or,
unreferenced, with 2+ Japanese characters. Unreferenced runs that are not text (code or image bytes that happen to
decode) are waived in script/bin/noise.tsv; single-character unreferenced runs are noise by rule.

TCCMN: TACTDATA/TCCMN.LZD (LZSS, tools/lzd.py, the same file on every disc) is TACT's common data, loaded at
0x800C0468; its text is the 37 方術 ability records (name, even-padded, then 20 bytes of fields) at +0xE60A and the
battle-map records (name + fields behind a u16 offset table) up to the end (docs/re/text.md §TCCMN). It is read as a
binary of the decompressed bytes with everything before TCCMN_TEXT zeroed (TIMs and map packs that decode as
garbage Shift-JIS); ids are the RAM address as above.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import codec  # noqa: E402
import eve  # noqa: E402
import sjscan  # noqa: E402

SCRIPT = ROOT / "script"
DISCS = (1, 2, 3)
EXE_NAME = {1: "SLPS_018.90", 2: "SLPS_018.91", 3: "SLPS_018.92"}
EXE_BASE, EXE_HDR = 0x80010000, 0x800
OVL_BASE = 0x800911B0
# EXE words that look like pointers into an overlay but are not text refs: the overlay table's 8 entry words
# (0x800528A8 + 36*i + 32; STAFF's 0x800911E8 fell inside a TACT string and a repoint hung the staff roll) and every
# use of the load base OVL_BASE itself (overlay loader / heap set-up).
EXE_NOT_REFS = {0x800528A8 + 36 * i + 32 for i in range(8)}
BINS ={"EXE": None, "EVENT": "EVENT.BIN", "ZMAP": "ZMAP.BIN", "TACT": "TACT.BIN", "KAKU": "KAKU.BIN",
        "GRED": "GRED.BIN", "OPENING": "OPENING.BIN", "STAFF": "STAFF.BIN", "TCCMN": "TACTDATA/TCCMN.LZD"}
UNUSED = {"GRED"}  # developer graphics editor, no loader found (docs/re/text.md)
TCCMN_BASE = 0x800C0468      # verified: TCCMN@800CEA72 (時増期丙) read there in a real battle (battle_n_move RAM)
TCCMN_TEXT = 0xE600          # first byte of TCCMN's text area (ability records); the rest before it is image/map data


def tree(disc):
    import build
    return build.unpack(disc) / "tree"


# ---------------------------------------------------------------- EVE


def eve_sites(data, dialect):
    """Yield (key, op, raw bytes, file offset of the bytes, kind, spk) for every text site; check other strings."""
    ops = eve.parse(data, dialect)
    pos = 0
    spk = None
    for o in ops:
        if o.off != pos:
            raise eve.ParseError(f"gap before op at {o.off:#x}")
        pos = o.end
        if o.code == 0x8D and len(o.args) == 2:
            spk = "%02X:%04X" % tuple(o.args)
        strs = o.strs
        if o.text:
            at, raw = o.text
            yield f"{o.off:05X}", o.code, raw, at, "line", spk
        elif o.code == 0x87:
            (at, raw), = strs
            yield f"{o.off:05X}", o.code, raw, at, "choice", spk
        elif o.code == 0xC0:
            for k, (at, raw) in enumerate(strs):
                yield f"{o.off:05X}.{k}", o.code, raw, at, "choice", spk
        elif o.code == 0xF5:
            (at, raw), = strs
            yield f"{o.off:05X}", o.code, raw, at, "printf", spk
        else:
            for at, raw in strs:
                if any(b >= 0x80 for b in raw):
                    raise eve.ParseError(f"non-ASCII string arg of op {o.code:02X} at {o.off:#x}")
    if pos != len(data):
        raise eve.ParseError(f"parse ended at {pos:#x} of {len(data):#x}")


def eve_files():
    """{content sha1: [(disc, rel path, bytes)]} in disc order."""
    groups = {}
    for d in DISCS:
        t = tree(d)
        for f in sorted(t.rglob("*.EVE"), key=lambda p: str(p).upper()):
            data = f.read_bytes()
            groups.setdefault(hashlib.sha1(data).hexdigest(), []).append((d, f.relative_to(t).as_posix(), data))
    return groups


def eve_json_path(rel):
    return SCRIPT / "eve" / (rel[:-4] + ".json")


def eve_doc(copies):
    d0, rel, data = copies[0]
    key = rel[:-4]
    lines = []
    for site, op, raw, at, kind, spk in eve_sites(data, eve.dialect_for(rel)):
        jp, wide = codec.eve_decode(raw)
        e = {"id": f"{key}@{site}", "kind": kind, "jp": jp, "en": ""}
        if wide:
            e["wide"] = wide
        if spk and kind == "line":
            e["spk"] = spk
        lines.append(e)
    return {"file": rel, "sha1": hashlib.sha1(data).hexdigest(), "copies": [f"disc{d}/{r}" for d, r, _ in copies],
            "lines": lines}


# ---------------------------------------------------------------- binaries


def bin_data(name, t):
    """(base address, bytes as loaded, file offset of byte 0) for one binary."""
    if name == "EXE":
        return EXE_BASE, (t / EXE_NAME[1]).read_bytes()[EXE_HDR:], EXE_HDR
    if name == "TCCMN":
        import lzd
        raw, _ = lzd.decompress((t / BINS[name]).read_bytes())
        return TCCMN_BASE, bytes(TCCMN_TEXT) + raw[TCCMN_TEXT:], 0
    return OVL_BASE, (t / BINS[name]).read_bytes(), 0


def ref_sites(base, data):
    """addr -> ["ptr@ADDR" | "lui@HI+LO"] for every pointer word / lui+low-half pair in one segment."""
    refs = {}
    n = len(data) // 4
    words = struct.unpack(f"<{n}I", data[:n * 4])
    for k, w in enumerate(words):
        if 0x80010000 <= w < 0x80200000:
            refs.setdefault(w, []).append(f"ptr@{base + 4 * k:08X}")
        if w >> 26 == 0xF:
            rt, hi = (w >> 16) & 31, w & 0xFFFF
            for j in range(1, 17):
                if k + j >= n:
                    break
                w2 = words[k + j]
                op, rs = w2 >> 26, (w2 >> 21) & 31
                if rs == rt and op in (0x09, 0x0D, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B):
                    lo = w2 & 0xFFFF
                    v = ((hi << 16) | lo if op == 0x0D
                         else ((hi << 16) + (lo - 0x10000 if lo & 0x8000 else lo)) & 0xFFFFFFFF)
                    refs.setdefault(v, []).append(f"lui@{base + 4 * k:08X}+{base + 4 * (k + j):08X}")
                    break
    return refs


def noise_waivers():
    p = SCRIPT / "bin" / "noise.tsv"
    out = {}
    if p.is_file():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln and not ln.startswith("#"):
                name, addr, *_ = ln.split("\t")
                out.setdefault(name, set()).add(int(addr, 16))
    return out


def cstr(data, st):
    end = data.index(b"\0", st)
    return data[st:end]


HALF = re.compile(r"[｡-ﾟ]")
HALF_RUN = re.compile(r"[｡-ﾟ]{3}")


def is_text(raw, minjp=1):
    """Valid Shift-JIS with only text controls (0A, 0D, 10-13 pad-button icons, 15), and either minjp full-width
    Japanese characters or a run of 3+ half-width katakana (KAKU's debug screens)."""
    if not raw or not codec.sjis_valid(raw, controls=b"\x0a\x0d\x10\x11\x12\x13\x15"):
        return False
    s = codec.sjis_decode(raw)
    full = len(codec.JP.findall(s)) - len(HALF.findall(s))
    return full >= minjp or bool(HALF_RUN.search(s))


def bin_strings(name, t, exe_refs=None):
    """[(addr, raw, refs)] text strings of one binary, plus [(addr, text)] unwaived runs left as noise."""
    base, data, _ = bin_data(name, t)
    waived = noise_waivers().get(name, set())
    refs = ref_sites(base, data)
    if name != "EXE":  # the EXE's own code may point into the overlay area too
        exe_base, exe, _ = bin_data("EXE", t)
        for a, r in (exe_refs or ref_sites(exe_base, exe)).items():
            r = [x for x in r if int(x.split("@")[1].split("+")[0], 16) not in EXE_NOT_REFS]
            if base <= a < base + len(data) and a != OVL_BASE and r:
                refs.setdefault(a, []).extend("exe:" + x for x in r)
    found = {}
    skip = set()  # bytes of waived strings
    for a in sorted(refs):
        st = a - base
        if 0 <= st < len(data) and b"\0" in data[st:]:
            raw = cstr(data, st)
            if a in waived:
                skip.update(range(st, st + len(raw) + 1))
            elif is_text(raw):
                found[st] = raw
    # String pools: code often references only the first string of a packed run (base + index * stride, e.g.
    # EVENT 0x80091FE4, one kanji per heroine). Follow each string to the next one after its NUL padding.
    todo = sorted(found)
    pooled = {}  # string start -> start of the string before it in the pool
    while todo:
        st = todo.pop()
        p = st + len(found[st]) + 1
        while p < len(data) and data[p] == 0 and p - st - len(found[st]) <= 4:
            p += 1
        if p < len(data) and data[p] and p not in found and base + p not in waived and b"\0" in data[p:]:
            raw = cstr(data, p)
            if is_text(raw):
                found[p] = raw
                pooled[p] = st
                todo.append(p)
    covered = set()
    for st, raw in found.items():
        covered.update(range(st, st + len(raw) + 1))
    noise = []
    # TCCMN's names are kanji only (鹿谷城, 時増期丙): no kana needed there. Elsewhere such runs are image or code bytes
    # (all checked, session 22), and the text is reached by reference instead.
    for off, s in sjscan.runs(data, 1, kana=name != "TCCMN"):
        if off in covered or off in skip or base + off in waived:
            continue
        st = off
        while st > 0 and data[st - 1] != 0 and off - st < 512:
            st -= 1
        raw = cstr(data, st)
        if not is_text(raw):  # tail of a longer string glued to non-text bytes: start at the first valid byte
            st = off
            while st > 0 and data[st - 1] != 0 and codec.sjis_valid(data[st - 1:off]) and off - st < 512:
                st -= 1
            raw = cstr(data, st)
        if base + st in waived:
            skip.update(range(st, st + len(raw) + 1))
        elif is_text(raw, 2) and st not in found:
            found[st] = raw
            covered.update(range(st, st + len(raw) + 1))
        elif not any(o in covered for o in range(off, off + 2)):
            noise.append((base + off, s))
    out = []
    for st, raw in sorted(found.items()):
        r = refs.get(base + st, [])
        note = None
        if not r:
            note = (f"no reference: packed after {name}@{base + pooled[st]:08X} (pool indexed from its first string?)"
                    if st in pooled else "no reference found (reached by base + offset?)")
        out.append((base + st, raw, r, note))
    return out, noise


def slot_size(data, st, raw, align=4):
    """Bytes from the string start through its NUL and any NUL padding after it (in-place room). TCCMN records
    pad a name only to an even length (align 2): the zeros after that are the record's fields."""
    p = st + len(raw) + 1
    while p < len(data) and data[p] == 0 and p % align:
        p += 1
    return p - st


def bin_doc(name, t, exe_refs=None):
    base, data, hdr = bin_data(name, t)
    strings, noise = bin_strings(name, t, exe_refs)
    lines = []
    for addr, raw, refs, note in strings:
        e = {"id": f"{name}@{addr:08X}", "jp": codec.sjis_decode(raw), "en": "",
             "max": slot_size(data, addr - base, raw, 2 if name == "TCCMN" else 4), "refs": refs}
        if note:
            e["notes"] = note
        if name in UNUSED:
            e["status"] = "unused"
        lines.append(e)
    rel = EXE_NAME[1] if name == "EXE" else BINS[name]
    return {"file": rel, "base": f"{base:08X}", "file_offset": f"{hdr:X}", "lines": lines}, noise


# ---------------------------------------------------------------- dump / check


def write_json(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def all_docs():
    """Yield (json path, fresh doc, noise list or None) for every text file."""
    for copies in eve_files().values():
        yield eve_json_path(copies[0][1]), eve_doc(copies), None
    t = tree(1)
    exe_base, exe, _ = bin_data("EXE", t)
    exe_refs = ref_sites(exe_base, exe)
    for name in BINS:
        doc, noise = bin_doc(name, t, exe_refs)
        yield SCRIPT / "bin" / f"{name}.json", doc, noise


def cmd_dump(force):
    n = skipped = 0
    for path, doc, _ in all_docs():
        if path.exists() and not force:
            skipped += 1
            continue
        write_json(path, doc)
        n += 1
    print(f"wrote {n} files, kept {skipped} existing (use --force to overwrite: it clears en)")
    return 0


def check():
    """List of problems: stale/missing/extra JSON, roundtrip failures, unwaived noise."""
    errs = []
    seen = set()
    eve_bytes = {}
    for copies in eve_files().values():
        eve_bytes[copies[0][1]] = copies[0][2]
    for path, fresh, noise in all_docs():
        seen.add(path)
        rel = path.relative_to(ROOT).as_posix()
        if not path.exists():
            errs.append(f"{rel}: missing (run tools/extract.py dump)")
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        old = {e["id"]: e for e in doc["lines"]}
        new = {e["id"]: e for e in fresh["lines"]}
        if old.keys() != new.keys():
            errs.append(f"{rel}: ids differ from the disc: missing {sorted(new.keys() - old.keys())[:3]}, "
                        f"extra {sorted(old.keys() - new.keys())[:3]}")
        for i, e in new.items():
            o = old.get(i)
            for k in ("jp", "wide", "kind", "spk", "max", "refs"):
                if o and o.get(k) != e.get(k):
                    errs.append(f"{rel}: {i}: {k} differs from the disc (re-run dump into a fresh dir and merge)")
        if "copies" in fresh and doc.get("copies") != fresh["copies"]:
            errs.append(f"{rel}: copies differ")
        errs += roundtrip(fresh, eve_bytes, rel)
        if noise is not None:
            for addr, s in noise:
                if len(codec.JP.findall(s)) >= 2:
                    errs.append(f"{rel}: unwaived Japanese run {addr:08X} {s!r} (extract it or add to noise.tsv)")
    for name in ("TCCMN",):  # read from disc 1, written to every disc: they must hold the same text
        one = bin_data(name, tree(1))[1]
        for d in DISCS[1:]:
            if bin_data(name, tree(d))[1] != one:
                errs.append(f"{BINS[name]}: disc {d} differs from disc 1 (script/bin/{name}.json is per disc now)")
    for p in SCRIPT.rglob("*.json"):
        if p not in seen:
            errs.append(f"{p.relative_to(ROOT).as_posix()}: no such text site on the discs")
    return errs


def roundtrip(doc, eve_bytes, rel):
    """encode(jp) == the original bytes for every entry of a fresh doc."""
    errs = []
    if "copies" in doc:
        data = eve_bytes[doc["file"]]
        sites = {f"{doc['file'][:-4]}@{s}": raw for s, _, raw, *_ in eve_sites(data, eve.dialect_for(doc["file"]))}
        for e in doc["lines"]:
            if codec.eve_encode(e["jp"], e.get("wide", "")) != sites[e["id"]]:
                errs.append(f"{rel}: {e['id']}: roundtrip mismatch")
    else:
        t = tree(1)
        name = doc["lines"][0]["id"].split("@")[0] if doc["lines"] else None
        if name:
            base, data, _ = bin_data(name, t)
            for e in doc["lines"]:
                addr = int(e["id"].split("@")[1], 16)
                if codec.sjis_encode(e["jp"]) != cstr(data, addr - base):
                    errs.append(f"{rel}: {e['id']}: roundtrip mismatch")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dump", "check"])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd == "dump":
        return cmd_dump(a.force)
    errs = check()
    for e in errs:
        print(e)
    print(f"{len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
