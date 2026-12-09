"""Inserter: script/ -> edited disc files for build.patches(disc). Engine notes: docs/re/engine.md.

    python -X utf8 tools/insert.py stats [--marker]     # per-file sizes against the load buffers

EVE scripts: every op-85 text argument becomes `1F lo hi 00`, a reference to a NUL-terminated string at file offset
(hi*256+lo)*2 in a bank appended after the bytecode (the reader in tools/asm/text.asm copies it as is). Jumps are
re-based to the shrunk bytecode. The bank holds renderer bytes: English as ASCII, untranslated lines expanded from
the original bytes exactly as the original reader did.

Modes: normal (en where filled, else the Japanese), marker (every line `[id] ...` filler; build.py --marker).
"""
import argparse
import json
import os
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codec  # noqa: E402
import eve  # noqa: E402
import lzd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
REF = 0x1F                  # first byte of a bank reference (not a control in the corpus)
LINE_BUF = 0x100            # the reader's output buffer 0x8002D4A4 (call stack follows)
EVENT_BUF = 0x20000         # EVENT.BIN script buffer, enlarged in tools/asm/text.asm
ZMAP_BUF = 0x18000          # ZMAP.BIN script buffer (B_, C_, FIE_C_, TANSAKU, ZMAP1)
ZMAP_LOADED = ("B_", "C_", "FIE_C_", "TANSAKU", "ZMAP")
FILLER = "The quick brown fox jumps over the lazy dog. " * 4

# Original EXE table at 0x8002D644: bytes 0x40-0x7F and 0xA0-0xDF -> Shift-JIS (index = byte - 0x40).
_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        _TABLE = {b: eve.BYTE2CH[b].encode("cp932") for b in eve.BYTE2CH}
    return _TABLE


def expand(raw):
    """Original EVE text bytes -> what the original reader 0x8002D3D0 wrote to its buffer (without the NUL)."""
    out, i, t = bytearray(), 0, table()
    while i < len(raw):
        b = raw[i]
        i += 1
        if b == 0x13:
            out.append(raw[i])
            i += 1
        elif b < 0x40:
            out.append(b)
        elif b in t:
            out += t[b]
        else:  # Shift-JIS pair
            out += raw[i - 1:i + 1]
            i += 1
    return bytes(out)


TOKEN = re.compile(r"\{(wait|[0-9A-F]{2})\}")


def encode_en(text):
    """English text -> renderer bytes: ASCII as is, \\n = 0D, {wait} = 15, {XX} = byte XX, other chars Shift-JIS."""
    out, i = bytearray(), 0
    for m in TOKEN.finditer(text + "{00}"):
        for ch in text[i:m.start()]:
            if ch == "\n":
                out.append(0x0D)
            elif ord(ch) < 0x80:
                if ch in "{}":
                    raise ValueError(f"stray brace in {text!r}")
                out.append(ord(ch))
            else:
                out += ch.encode("cp932")
        if m.start() < len(text):
            out.append(0x15 if m.group(1) == "wait" else int(m.group(1), 16))
        i = m.end()
    return bytes(out)


def short_id(eid):
    """EVENT1/N0@00011 -> 1N0@0011 (dir digit, name, offset without the 5th digit when 0)."""
    d, rest = eid.split("/", 1)
    name, off = rest.split("@")
    return f"{d[-1]}{name}@{off.lstrip('0') or '0'}"


def marker(e, width=32):
    """[id] filler laid out like the Japanese: same number of lines and boxes, each line `width` characters."""
    jp = e["jp"]
    boxes = jp.split("{wait}")
    out, first, k = [], True, 0
    for bi, box in enumerate(boxes):
        if bi == len(boxes) - 1 and not box:
            break
        lines = []
        for _ in box.split("\n"):
            if first:
                head = f"[{short_id(e['id'])}]"
                lines.append(head + FILLER[:max(0, width - len(head))])
                first = False
            else:
                lines.append(FILLER[k % 45:k % 45 + width].strip().ljust(width, "."))
                k += 7
        out.append("\n".join(lines))
    text = "{wait}".join(out)
    if jp.endswith("{wait}"):
        text += "{wait}"
    return text


def eve_line_bytes(e, raw, mode, overrides):
    if e["id"] in overrides:
        return encode_en(overrides[e["id"]])
    if mode == "marker":
        return encode_en(marker(e))
    if e.get("en"):
        return encode_en(e["en"])
    return expand(raw)


# Ops whose S arguments are drawn as text, raw (plain Shift-JIS/ASCII, no table: the op-87 handler EVENT 0x8009D824
# stores the script pointer as window 3's text, drawn by the ASCII-capable string drawer). They stay inline.
INLINE_OPS = {0x87: "choice", 0xC0: "choice", 0xF5: "printf"}
OPTION_MAX = 40             # bytes per choice option: one row of the 40-byte text grid (docs/re/engine.md)


def marker_inline(e, raw):
    """Marker for a choice or printf entry: `[id]` first, the same number of options, each 24 characters."""
    sid = short_id(e["id"])
    if e["kind"] == "printf":   # keep every %d the format consumes
        return f"[{sid}]" + " %d" * raw.count(b"%d")
    opts = e["jp"].split("\n")
    return "\n".join((f"[{sid}]" if k == 0 else f"{k + 1}.") + " " + FILLER[k * 7:k * 7 + 24 - len(sid) + 1].strip()
                     for k in range(len(opts)))


def inline_bytes(e, raw, mode, overrides):
    if e["id"] in overrides:
        return encode_en(overrides[e["id"]])
    if mode == "marker":
        return encode_en(marker_inline(e, raw))
    if e.get("en"):
        return encode_en(e["en"])
    return raw


def inline_op(data, o, entries, mode, overrides, name):
    """The op's bytes with each choice/printf string argument re-encoded in place (NUL-terminated)."""
    key = f"{o.off:05X}"
    first = o.strs[0][0]
    if any(at > first for at, _ in o.jumps):
        raise ValueError(f"{name}: jump operand after a string at {o.off:#x}")
    out, prev = bytearray(), o.off
    for k, (at, raw) in enumerate(o.strs):
        e = entries[key if o.code != 0xC0 else f"{key}.{k}"]
        s = inline_bytes(e, raw, mode, overrides)
        if b"\0" in s:
            raise ValueError(f"{e['id']}: NUL inside a string")
        if e["kind"] == "choice":
            for opt in s.split(b"\r"):
                if len(opt) > OPTION_MAX:
                    raise ValueError(f"{e['id']}: option of {len(opt)} bytes, a row holds {OPTION_MAX}")
        out += data[prev:at] + s + b"\0"
        prev = at + len(raw) + 1
    out += data[prev:o.end]
    return bytes(out)


def rebuild_eve(data, dialect, entries, mode="normal", overrides=None, name="?", info=None):
    """Original EVE bytes + {id site: entry} -> new EVE bytes (bytecode with bank refs + bank).
    `info` (a dict), if given, gets code_len: where the bytecode ends and the bank starts."""
    overrides = overrides or {}
    ops = eve.parse(data, dialect)
    texts = []                       # (index into pieces, bank bytes)
    pieces, newpos = [], {}
    pos = 0
    for o in ops:
        newpos[o.off] = pos
        if o.text:
            at, raw = o.text
            head, tail = data[o.off:at], data[at + len(raw) + 1:o.end]
            e = entries[f"{o.off:05X}"]
            pieces.append(head)
            texts.append((len(pieces), eve_line_bytes(e, raw, mode, overrides), e["id"]))
            pieces.append(b"\0\0\0\0")
            pieces.append(tail)
            pos += len(head) + 4 + len(tail)
        elif o.code in INLINE_OPS and o.strs:
            seg = inline_op(data, o, entries, mode, overrides, name)
            pieces.append(seg)
            pos += len(seg)
        else:
            pieces.append(data[o.off:o.end])
            pos += o.end - o.off
    newpos[len(data)] = pos
    code_len = pos
    # Jump fix-up: patch each J operand inside the copied op bytes.
    out = bytearray()
    pi = 0
    rebuilt = []
    for o in ops:
        if o.text:
            head = bytearray(pieces[pi])
            ref = pieces[pi + 1]
            tail = bytearray(pieces[pi + 2])
            pi += 3
            seg, segoff = head, o.off
        else:
            seg = bytearray(pieces[pi])
            pi += 1
            segoff = o.off
            ref = tail = None
        for at, target in o.jumps:
            if target not in newpos:
                raise ValueError(f"{name}: jump at {at:#x} to {target:#x} is not an op start")
            rel = at - segoff
            if rel + 2 > len(seg):
                raise ValueError(f"{name}: jump operand after a text argument at {at:#x}")
            struct.pack_into("<H", seg, rel, newpos[target])
        rebuilt.append(seg)
        if ref is not None:
            rebuilt.append(None)          # placeholder for the reference
            rebuilt.append(tail)
    # Bank after the code: even offsets, (off/2) bytes neither 00 nor 13, so the argument stays a plain text string.
    bank = bytearray()
    seen = {}
    refs = []
    base = code_len
    for _, s, eid in texts:
        if len(s) + 1 > LINE_BUF:
            raise ValueError(f"{eid}: {len(s) + 1} bytes, line buffer holds {LINE_BUF}")
        if s in seen:
            refs.append(seen[s])
            continue
        while True:
            off = base + len(bank)
            if off % 2:
                bank.append(0)
                continue
            u = off // 2
            if u & 0xFF in (0, 0x13) or u >> 8 in (0, 0x13):   # 13 = escape in the T parser
                bank += b"\0\0"
                continue
            break
        if u > 0xFFFF:
            raise ValueError(f"{name}: bank passes 128 KiB at {eid}")
        seen[s] = u
        refs.append(u)
        bank += s + b"\0"
    ri = 0
    for i, seg in enumerate(rebuilt):
        if seg is None:
            u = refs[ri]
            ri += 1
            out += bytes([REF, u & 0xFF, u >> 8, 0])
        else:
            out += seg
    assert len(out) == code_len
    if info is not None:
        info["code_len"] = code_len
    return bytes(out + bank)


def eve_docs():
    for p in sorted((SCRIPT / "eve").rglob("*.json")):
        yield json.loads(p.read_text(encoding="utf-8"))


def buffer_for(rel):
    return ZMAP_BUF if Path(rel).name.upper().startswith(ZMAP_LOADED) else EVENT_BUF


def eve_patches(disc, tree_of, mode="normal", overrides=None):
    """{disc path: bytes} for every EVE copy on this disc."""
    out = {}
    for doc in eve_docs():
        mine = [c.split("/", 1)[1] for c in doc["copies"] if c.startswith(f"disc{disc}/")]
        if not mine:
            continue
        data = (tree_of(disc) / mine[0]).read_bytes()
        entries = {e["id"].split("@", 1)[1]: e for e in doc["lines"]}
        new = rebuild_eve(data, eve.dialect_for(doc["file"]), entries, mode, overrides, doc["file"])
        limit = buffer_for(doc["file"])
        if len(new) > limit:
            raise ValueError(f"{doc['file']}: {len(new)} bytes, its load buffer holds {limit}")
        for rel in mine:
            out[rel] = new
    return out


# ---------------------------------------------------------------- binary strings (script/bin)

BIN_FILES = {"EXE": None, "EVENT": "EVENT.BIN", "ZMAP": "ZMAP.BIN", "TACT": "TACT.BIN", "KAKU": "KAKU.BIN",
             "TCCMN": "TACTDATA/TCCMN.LZD"}
BIN_TAG = {"EXE": "X", "EVENT": "E", "ZMAP": "Z", "TACT": "T", "KAKU": "K", "TCCMN": "C"}
LZD_BINS = {"TCCMN"}        # LZSS files (tools/lzd.py): edited decompressed, re-encoded (must fit the file's sectors)
EXE_NAME = {1: "SLPS_018.90", 2: "SLPS_018.91", 3: "SLPS_018.92"}
# Kept as is in a marker: printf conversions, control tokens, raw bytes, line breaks.
BIN_KEEP = re.compile(r"%[-+ #0-9.]*[a-zA-Z%]|\{\w+(?::[0-9A-F]{2})?\}|\[[0-9A-F]{2}\]|\n")
BIN_FILL = "abcdefghijklmnopqrstuvwxyz" * 4


def bin_marker(e, tag):
    """Same byte length as the Japanese: each text run becomes ASCII filler of its byte width (a kanji = 2 cells),
    the first run starts with `tag`; printf conversions, control tokens and line breaks stay where they were."""
    out, i, first = [], 0, True
    for m in list(BIN_KEEP.finditer(e["jp"])) + [None]:
        seg = e["jp"][i:m.start() if m else len(e["jp"])]
        if seg:
            n = len(codec.sjis_encode(seg))
            fill = (tag + "." + BIN_FILL)[:n] if first else BIN_FILL[:n]
            first = False
            out.append(fill)
        if m:
            out.append(m.group())
            i = m.end()
    return "".join(out)


def bin_docs():
    for name in BIN_FILES:
        yield name, json.loads((SCRIPT / "bin" / f"{name}.json").read_text(encoding="utf-8"))


def bin_patches(disc, tree_of, mode="normal", overrides=None):
    """{disc path: bytes} for the EXE and overlays whose strings change, each written in place (within `max`).
    A string longer than its room needs relocation (phase 7) and is refused."""
    overrides = overrides or {}
    out = {}
    # debug bisection: INSERT_BINS=EXE,ZMAP edits only those binaries; INSERT_BIN_IDS=lo:hi only entries k in [lo, hi)
    only = os.environ.get("INSERT_BINS")
    lo_hi = [int(x) for x in os.environ["INSERT_BIN_IDS"].split(":")] if os.environ.get("INSERT_BIN_IDS") else None
    for name, doc in bin_docs():
        if only is not None and name not in only.split(","):
            continue
        rel = EXE_NAME[disc] if name == "EXE" else BIN_FILES[name]
        orig = (tree_of(disc) / rel).read_bytes()
        if name in LZD_BINS:
            orig = lzd.decompress(orig)[0]
        data = bytearray(orig)
        base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
        written_to = -1     # end of the last string written: a string inside it is a tail the linker shared
        for k, e in enumerate(doc["lines"]):
            if e.get("status") == "unused":
                continue
            jp = codec.sjis_encode(e["jp"])
            off = int(e["id"].split("@")[1], 16) - base + foff
            if orig[off:off + len(jp) + 1] != jp + b"\0":
                raise ValueError(f"disc{disc} {e['id']}: disc bytes differ from script/bin")
            if off < written_to:
                if e["id"] in overrides or (mode != "marker" and e.get("en")):
                    raise ValueError(f"{e['id']}: shares its bytes with the string before it (relocate, phase 7)")
                continue
            if lo_hi and not lo_hi[0] <= k < lo_hi[1]:
                continue
            if e["id"] in overrides:
                text = overrides[e["id"]]
            elif mode == "marker":
                text = bin_marker(e, f"{BIN_TAG[name]}{k}")
            elif e.get("en"):
                text = e["en"]
            else:
                continue
            new = codec.sjis_encode(text)
            if b"\0" in new:
                raise ValueError(f"{e['id']}: NUL inside a string")
            if len(new) + 1 > e["max"]:
                raise ValueError(f"{e['id']}: {len(new)} bytes, room for {e['max'] - 1} in place")
            data[off:off + e["max"]] = new + bytes(e["max"] - len(new))
            written_to = off + e["max"]
        if data != orig:
            out[rel] = lzd.compress(bytes(data)) if name in LZD_BINS else bytes(data)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["stats"])
    ap.add_argument("--marker", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT))
    import build
    tree_of = lambda d: build.unpack(d) / "tree"  # noqa: E731
    for d in (1, 2, 3):
        p = eve_patches(d, tree_of, "marker" if a.marker else "normal")
        for rel, data in sorted(p.items(), key=lambda kv: -len(kv[1]))[:5]:
            orig = (tree_of(d) / rel).stat().st_size
            print(f"disc{d} {rel:24} {orig:6} -> {len(data):6}  (buffer {buffer_for(rel):#x})")


if __name__ == "__main__":
    main()
