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


def paged(b):
    """A mid-line 0x15 (an extra English box, D13) waits for the button but does not clear the box: the next text
    types on after it. Follow each 0x15 that has more text after it with 0x0C (clear the box; verified in game,
    session 53). The Japanese has no mid-line 0x15."""
    out = bytearray()
    for i, c in enumerate(b):
        out.append(c)
        if c == 0x15 and i + 1 < len(b) and b[i + 1] != 0x0C:
            out.append(0x0C)
    return bytes(out)


def eve_line_bytes(e, raw, mode, overrides):
    if e["id"] in overrides:
        return paged(encode_en(overrides[e["id"]]))
    if mode == "marker":
        return paged(encode_en(marker(e)))
    if e.get("en"):
        return paged(encode_en(e["en"]))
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
    `info` (a dict), if given, gets code_len: where the bytecode ends and the bank starts, and newpos: {original op
    offset: new offset}."""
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
        info["newpos"] = newpos      # original op offset (and len(data)) -> offset in the new file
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


# Relocation (docs/re/engine.md §Relocated strings). A string longer than its room moves into the room other strings
# left (a relocated string's whole slot, the tail of one that shrank) or, for these overlays, past the file's end:
# RAM there is unreferenced up to the limit (the overlay's heap base; checked by tests/test_insert.py).
GROW_LIMIT = {"EVENT": 0x800DD000,  # EVENT's heap base (lui pair at EVENT 0x80093604)
              "KAKU": 0x800D99D0,   # the next heap base in KAKU's table EXE 0x80011BC8 (entries 4/5)
              "ZMAP": 0x800D5800}   # ZMAP's first own reference past its end is 0x800D59F0 (lui); heap 0x800E0000;
#                                     0x800D5800..0x800D5900 holds code from tools/asm/text.asm (ZMAP_CODE)
KAKU_HEAP_WORD = 0x80011BDC         # EXE word: KAKU table entry 2's heap base, = KAKU's file end; moved past growth
OVL_END = {"EVENT": 0x800D99D0, "KAKU": 0x800D8618, "ZMAP": 0x800D4FC8}
# can't grow (TACT's unit table starts at its file end; the EXE ends in its BSS): every translated string with
# in-file refs moves, so the room comes free as whole runs
COMPACT = {"TACT", "EXE"}
BIN_ORDER = ["EVENT", "ZMAP", "TACT", "KAKU", "TCCMN", "EXE"]  # EXE last: overlays queue writes to EXE words


def _hi(a, ori=False):
    return a >> 16 if ori else ((a + 0x8000) >> 16) & 0xFFFF


def _lui_own(data, base, foff, ref):
    """True if a `lui@H+L` pair's lui feeds only L: L is `addiu/ori x, rt, lo`, nothing between H and L touches rt
    or branches (a branch right before L is fine: L runs in its delay slot), and after L rt is written again before
    anything reads it, with no branch in between (or L itself overwrites rt). Then the lui may take a new high half."""
    kind, loc = ref.split("@")
    if kind != "lui":
        return False
    h, lo_at = (int(x, 16) for x in loc.split("+"))
    w = lambda a: struct.unpack_from("<I", data, a - base + foff)[0]  # noqa: E731
    flow = lambda x: (x >> 26) in (1, 2, 3, 4, 5, 6, 7) or ((x >> 26) == 0 and (x & 0x3F) in (8, 9))  # noqa: E731
    rt = (w(h) >> 16) & 31
    lw = w(lo_at)
    if lw >> 26 not in (0x09, 0x0D) or (lw >> 21) & 31 != rt:
        return False
    for a in range(h + 4, lo_at, 4):
        x = w(a)
        if flow(x) and a != lo_at - 4:
            return False
        if rt in ((x >> 21) & 31, (x >> 16) & 31, (x >> 11) & 31):
            return False
    if (lw >> 16) & 31 == rt or flow(w(lo_at - 4)):
        return (lw >> 16) & 31 == rt
    for a in range(lo_at + 4, lo_at + 4 * 9, 4):
        x = w(a)
        op = x >> 26
        if flow(x):
            return False
        if op == 0:
            reads, dest = ((x >> 21) & 31, (x >> 16) & 31), (x >> 11) & 31
        elif 0x08 <= op <= 0x0F or 0x20 <= op <= 0x26:
            reads, dest = ((x >> 21) & 31,) if op != 0x0F else (), (x >> 16) & 31
        else:
            reads, dest = ((x >> 21) & 31, (x >> 16) & 31), None
        if rt in reads:
            return False
        if dest == rt:
            return True
    return False


def _inline_copy(data, base, foff, ref):
    """True if a `lui@H+L` pair's address feeds an inlined struct copy: the compiler copies a `char s[] = "..."`
    initialiser with lwl/lwr/lw/lb from the register L sets, a fixed sizeof(s) bytes (unrolled, or a 16-byte loop
    plus a tail), so a relocated or longer string is cut at the Japanese length with no NUL (ZMAP 0x800A1EBC, the
    map's "council time" line, and the stat labels at 0x800A5474; docs/re/engine.md)."""
    kind, loc = ref.split("@")
    if not kind.endswith("lui") or "+" not in loc:
        return False
    lo_at = int(loc.split("+")[1], 16)
    w = lambda a: struct.unpack_from("<I", data, a - base + foff)[0]  # noqa: E731
    dst = (w(lo_at) >> 16) & 31
    for a in range(lo_at + 4, lo_at + 4 * 7, 4):
        x = w(a)
        if x >> 26 in (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26) and (x >> 21) & 31 == dst:
            return True
    return False


class WriteLog:
    """Every byte bin_patches changes in one file, for romdiff's write check (build.verify_bins): strings and
    reference words are writes; room a string gives up (the padding after an in-place string, a moved string's old
    room, overlay growth) is free and must end as zeros. A relocated string may only take free room, so two strings
    never share bytes, and a later write over an earlier one shows as a mismatch."""

    def __init__(self, orig):
        self.orig, self.writes, self.free = orig, [], []

    def wrote(self, off, new, by):
        self.writes.append((off, bytes(new), by))

    def freed(self, lo, hi):
        if hi > lo:
            self.free.append((lo, hi))

    def take(self, lo, hi, by):
        """Carve [lo, hi) out of free room; it must be free end to end (adjacent free spans join)."""
        hit = sorted(s for s in self.free if s[0] < hi and s[1] > lo)
        at = lo
        for a, b in hit:
            if a > at:
                break
            at = max(at, b)
        if at < hi:
            raise ValueError(f"{by}: bytes {lo:#x}..{hi:#x} are not free room")
        self.free = [s for s in self.free if s not in hit] + [
            x for a, b in hit for x in ((a, min(b, lo)), (max(a, hi), b)) if x[1] > x[0]]

    def entries(self, size):
        """romdiff writes: (offset, original bytes, new bytes, by); past the original end the original reads 0xFF."""
        def orig(lo, hi):
            return self.orig[lo:hi] + b"\xff" * max(0, hi - max(lo, len(self.orig)))
        out = [(off, orig(off, off + len(new)), new, by) for off, new, by in self.writes]
        return out + [(lo, orig(lo, min(hi, size)), bytes(min(hi, size) - lo), "free room")
                      for lo, hi in self.free if lo < size]


def bin_patches(disc, tree_of, mode="normal", overrides=None, plan=None, logs=None):
    """{disc path: bytes} for the EXE and overlays whose strings change. A string that fits its room (`max`, through
    the NUL padding) is written in place; a longer one is relocated and every `refs` entry rewritten (ptr words;
    lui pairs keep their lui, so the new address keeps the high half). `plan`, if a dict, gets id -> new address.
    `logs`, if a dict, gets disc path -> WriteLog (not for TCCMN, which is rebuilt whole)."""
    overrides = overrides or {}
    out, exe_words = {}, {}  # exe_words: EXE address -> (expected word, new word), queued by overlays
    # debug bisection: INSERT_BINS=EXE,ZMAP edits only those binaries; INSERT_BIN_IDS=lo:hi only entries k in [lo, hi)
    only = os.environ.get("INSERT_BINS")
    lo_hi = [int(x) for x in os.environ["INSERT_BIN_IDS"].split(":")] if os.environ.get("INSERT_BIN_IDS") else None
    docs = dict(bin_docs())
    exe_copies = {} if mode == "marker" else _exe_in_place(docs["EXE"], overrides)
    for name in BIN_ORDER:
        doc = docs[name]
        if only is not None and name not in only.split(","):
            continue
        rel = EXE_NAME[disc] if name == "EXE" else BIN_FILES[name]
        orig = (tree_of(disc) / rel).read_bytes()
        if name in LZD_BINS:
            orig = lzd.decompress(orig)[0]
        data = bytearray(orig)
        base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
        if name == "TCCMN":
            texts = {}
            for k, e in enumerate(doc["lines"]):
                if e.get("status") == "unused" or (lo_hi and not lo_hi[0] <= k < lo_hi[1]):
                    continue
                text = overrides.get(e["id"]) if e["id"] in overrides else (
                    bin_marker(e, f"{BIN_TAG[name]}{k}") if mode == "marker" else e.get("en") or None)
                if text is not None:
                    texts[int(e["id"].split("@")[1], 16) - base + foff] = (codec.sjis_encode(e["jp"]),
                                                                         codec.sjis_encode(text))
            data = tccmn_rebuild(orig, texts)
            if data != orig:
                out[rel] = lzd.compress(data)
            continue
        addr = lambda o: o - foff + base  # noqa: E731
        log = WriteLog(orig)
        written_to, parent = -1, None
        free, movers, pinned = [], [], set()
        copies = {}  # bytes -> file offset of a string already written: an identical mover points there
        for k, e in enumerate(doc["lines"]):
            if e.get("status") == "unused":
                continue
            jp = codec.sjis_encode(e["jp"])
            off = int(e["id"].split("@")[1], 16) - base + foff
            if orig[off:off + len(jp) + 1] != jp + b"\0":
                raise ValueError(f"disc{disc} {e['id']}: disc bytes differ from script/bin")
            inner = off < written_to  # a tail the linker shared with the string before it
            text = None
            if e["id"] in overrides:
                text = overrides[e["id"]]
            elif mode == "marker":
                text = None if inner else bin_marker(e, f"{BIN_TAG[name]}{k}")
            elif e.get("en"):
                text = e["en"]
            if lo_hi and not lo_hi[0] <= k < lo_hi[1]:
                text = None
            if inner:
                if text is None:
                    pinned.add(parent)  # its parent's bytes must stay where they are
                    continue
            else:
                parent, written_to = off, off + e["max"]
                if text is None:
                    continue
            new = codec.sjis_encode(text)
            if b"\0" in new:
                raise ValueError(f"{e['id']}: NUL inside a string")
            fixed = [r for r in e.get("refs") or [] if _inline_copy(orig, base, foff, r)]
            if fixed and mode != "marker" and len(new) > len(jp):
                raise ValueError(f"{e['id']}: {len(new)} bytes, but {fixed[0]} copies the string with an inlined "
                                 f"fixed-size copy of {len(jp) + 1} bytes (the Japanese + NUL): at most {len(jp)}")
            compact = (mode != "marker" and name in COMPACT and e.get("refs")
                       and not any(r.startswith("exe:") for r in e["refs"]))
            if not inner and len(new) + 1 <= e["max"] and not compact:
                data[off:off + e["max"]] = new + bytes(e["max"] - len(new))
                free.append((off + len(new) + 1, off + e["max"]))
                log.wrote(off, new + b"\0", e["id"])
                log.freed(off + len(new) + 1, off + e["max"])
                if off % 4 == 0:
                    copies.setdefault(new, off)
            else:
                movers.append((off, 0 if inner else e["max"], e, new))
        for off, room, e, new in movers:
            if not e.get("refs"):
                raise ValueError(f"{e['id']}: {len(new)} bytes, room for {max(room - 1, 0)} in place, and no "
                                 "known reference to relocate it")
            if room and off not in pinned:
                data[off:off + room] = bytes(room)
                free.append((off, off + room))
                log.freed(off, off + room)
        end = len(data)
        if name in GROW_LIMIT and movers:
            assert addr(end) == OVL_END[name], (name, hex(addr(end)))
            free.append((end, GROW_LIMIT[name] - base + foff))
            log.freed(end, GROW_LIMIT[name] - base + foff)
        merged = []
        for a, b in sorted((a, b) for a, b in free if b > a):
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else:
                merged.append((a, b))
        free = merged
        # largest first, each into the smallest gap that takes it; a lui-referenced string keeps its high half
        for off, room, e, new in sorted(movers, key=lambda m: -len(m[3])):
            old = addr(off)
            luis = [r for r in e["refs"] if r.split("@")[0].endswith("lui") and not _lui_own(data, base, foff, r)]
            s = copies.get(new)
            if s is None and name not in ("EXE", "TCCMN") and new in exe_copies:
                s = exe_copies[new] - base + foff  # the EXE stays loaded under every overlay
            if s is not None and not (luis and (_hi(addr(s)) != _hi(old) or _hi(addr(s), True) != _hi(old, True))):
                if plan is not None:
                    plan[e["id"]] = addr(s)
                for r in e["refs"]:
                    _reloc(name, data, base, foff, exe_words, r, old, addr(s), e["id"], log)
                continue
            best = None
            # 4-aligned like the linker's strings (the copy routines take a word path when both ends are aligned);
            # the last few may sit unaligned (byte path), only where no aligned gap is left
            align = 3 if name not in COMPACT and any(((a + 3) & ~3) + len(new) + 1 <= b for a, b in free) else 0
            for g, (a, b) in enumerate(free):
                s = (a + align) & ~align
                if s + len(new) + 1 > b:
                    continue
                if luis and any(_hi(addr(s)) != _hi(old) or _hi(addr(s), True) != _hi(old, True) for _ in luis):
                    continue
                if best is None or b - a < free[best][1] - free[best][0]:
                    best = g
            if best is None:
                gaps = sorted((b - a for a, b in free), reverse=True)
                raise ValueError(f"{e['id']}: no room to relocate {len(new) + 1} bytes (lui-bound {bool(luis)}; "
                                 f"{len(gaps)} gaps, largest {gaps[:5]}, {sum(gaps)} bytes)")
            a, b = free[best]
            s = (a + align) & ~align
            if s + len(new) + 1 > len(data):
                data += bytes(s + len(new) + 1 - len(data))
            data[s:s + len(new) + 1] = new + b"\0"
            log.take(s, s + len(new) + 1, e["id"])
            log.wrote(s, new + b"\0", f"{e['id']} (moved)")
            copies.setdefault(new, s)
            free[best:best + 1] = [x for x in ((a, s), (s + len(new) + 1, b)) if x[1] > x[0]]
            if plan is not None:
                plan[e["id"]] = addr(s)
            for r in e["refs"]:
                _reloc(name, data, base, foff, exe_words, r, old, addr(s), e["id"], log)
        if len(data) > end:
            data += bytes(-len(data) % 4)
            if name == "KAKU":
                exe_words[KAKU_HEAP_WORD] = (OVL_END["KAKU"], (addr(len(data)) + 15) & ~15)
        if name == "EXE":
            for a, (want, new_word) in exe_words.items():
                o = a - base + foff
                got = struct.unpack_from("<I", data, o)[0]
                if got != want:
                    raise ValueError(f"EXE word {a:08X}: {got:08X}, expected {want:08X}")
                struct.pack_into("<I", data, o, new_word)
                log.wrote(o, struct.pack("<I", new_word), f"EXE word {a:08X} (queued by an overlay)")
        if data != orig:
            out[rel] = lzd.compress(bytes(data)) if name in LZD_BINS else bytes(data)
            if logs is not None:
                logs[rel] = log
    return out


# ZMAP name records (docs/re/engine.md §Name plates): 12 bytes each from 0x800C90DC, u32 name, u32 kana reading, u8
# name plate size, u8 reading plate size (12 px units). Records 0-35 generals, 37-65 castles, 68-75 places. Four
# drawers (ZMAP 0x80095D50, 0x800969B4, 0x800973A4, 0x80097894) centre the name at x - size*6 and draw the plate
# size*12 px plus 8 px caps, so a size left at the kanji count cut "Kutani" to "Kutan" under the portrait.
PLATE_TABLE, PLATE_RECORDS = 0x800C90DC, 76


def cells(raw):
    """Half-width cells of an encoded string up to its NUL: ASCII and half-width kana 1, Shift-JIS 2."""
    n = i = 0
    while i < len(raw) and raw[i]:
        wide = 0x81 <= raw[i] <= 0x9F or 0xE0 <= raw[i] <= 0xFC
        n, i = n + (2 if wide else 1), i + (2 if wide else 1)
    return n


def plate_spans():
    """ZMAP RAM addresses (start, length) of every record's two size bytes."""
    return [(PLATE_TABLE + 12 * k + 8, 2) for k in range(PLATE_RECORDS)]


def zmap_plates(orig, new, base=0x800911B0):
    """ZMAP.BIN `new` with each name record's plate sizes set from its (English) strings: ceil(cells / 2), never
    below the original's. Checks the table is where it was found (record 0 = 九峪 / クタニ, size 2 / 3)."""
    at = lambda a: a - base  # noqa: E731
    if orig[at(PLATE_TABLE) + 8:at(PLATE_TABLE) + 10] != b"\x02\x03":
        raise SystemExit("zmap_plates: ZMAP name records not at 0x800C90DC")
    out = bytearray(new)
    for k in range(PLATE_RECORDS):
        rec = at(PLATE_TABLE + 12 * k)
        for field in range(2):
            ptr = struct.unpack_from("<I", out, rec + 4 * field)[0]
            if not base <= ptr < base + len(out):
                continue
            need = (cells(out[at(ptr):at(ptr) + 64]) + 1) // 2
            out[rec + 8 + field] = max(orig[rec + 8 + field], need)
    return bytes(out)


def bin_allowed(disc, tree_of):
    """{disc path: [(lo, hi) file-offset spans]} where bin_patches may change bytes (decompressed for LZD files):
    each string's room, every reference word (ptr word, lui and its low half, `exe:` words in the EXE), the room
    past an overlay's end up to GROW_LIMIT, the KAKU heap word, and for TCCMN the header and the text sections
    (rebuilt whole). The build checks its output against these with romdiff (build.verify_bins)."""
    spans, docs = {}, dict(bin_docs())
    exe_doc = docs["EXE"]
    exe_rel = EXE_NAME[disc]
    exe_at = lambda a: a - int(exe_doc["base"], 16) + int(exe_doc["file_offset"], 16)  # noqa: E731
    spans[exe_rel] = [(exe_at(KAKU_HEAP_WORD), exe_at(KAKU_HEAP_WORD) + 4)]
    for name in BIN_ORDER:
        doc = docs[name]
        rel = exe_rel if name == "EXE" else BIN_FILES[name]
        out = spans.setdefault(rel, [])
        if name == "TCCMN":
            dec = lzd.decompress((tree_of(disc) / rel).read_bytes())[0]
            out += [(0, 0x0C + 8 * 5), (struct.unpack_from("<I", dec, 0x0C + 8 * TCCMN_TEXT[0])[0], 1 << 30)]
            continue
        base, foff = int(doc["base"], 16), int(doc["file_offset"], 16)
        at = lambda a: a - base + foff  # noqa: E731
        for e in doc["lines"]:
            if e.get("status") == "unused":
                continue
            off = at(int(e["id"].split("@")[1], 16))
            out.append((off, off + e["max"]))
            for r in e.get("refs", []):
                kind, loc = r.split("@")
                words = [int(x, 16) for x in loc.split("+")]
                into = spans[exe_rel] if kind.startswith("exe:") else out
                conv = exe_at if kind.startswith("exe:") else at
                into += [(conv(w), conv(w) + 4) for w in words]
        if name in GROW_LIMIT:
            out.append((at(OVL_END[name]), at(GROW_LIMIT[name])))
    return spans


# TCCMN (decompressed): u32 1 (tables), u32 0x0C (table offset), u32 5 (entries), then at 0x0C one (offset, size)
# pair per section. TACT
# (CMNDATA init, 0x800A36BC) unpacks it into a scratch buffer, turns the offsets into pointers (0x80093860) and copies
# each section into the heap (0x80095eac + 0x8002fe94), so nothing points at fixed places inside the file. Sections
# 3 (方術 abilities) and 4 (battle maps) hold the text: u16 byte size, u16 record count, u16 record offsets in
# halfwords from the section start, then records: name + NUL padded to even, then fixed fields.
TCCMN_TEXT = (3, 4)
TCCMN_GROW = 0x400          # sanity bound on growth (the scratch buffer sits under [0x800BCFBC] - 0x20000)


def tccmn_rebuild(dec, texts):
    """Rewrite TCCMN's text sections with new names. `texts`: file offset of a record's name -> (jp bytes, new
    bytes). Sections keep their order; the header gets the new offsets and sizes."""
    one, at, count = struct.unpack_from("<3I", dec, 0)
    assert (one, at) == (1, 0x0C), (one, at)
    secs = [list(struct.unpack_from("<2I", dec, at + 8 * k)) for k in range(count)]
    assert all(secs[k][0] + secs[k][1] <= secs[k + 1][0] for k in range(count - 1)) and TCCMN_TEXT == (3, 4) \
        and count == 5 and secs[4][0] + secs[4][1] == len(dec), secs
    out = bytearray(dec[:secs[3][0]])
    used = set()
    for k in TCCMN_TEXT:
        off, size = secs[k]
        out += bytes(-len(out) % 4)
        sec = dec[off:off + size]
        total, n = struct.unpack_from("<2H", sec, 0)
        offs = list(struct.unpack_from(f"<{n}H", sec, 4))
        assert total == size and offs[0] * 2 == 4 + 2 * n, (k, total, size, offs[0])
        body = bytearray()
        new_offs = []
        for o, end in zip(offs, offs[1:] + [size // 2]):
            rec = sec[2 * o:2 * end]
            nl = rec.index(b"\0")
            room = (nl + 2) & ~1
            jp, new = texts.get(off + 2 * o, (rec[:nl], rec[:nl]))
            if jp != rec[:nl]:
                raise ValueError(f"TCCMN {off + 2 * o:#x}: disc bytes differ from script/bin")
            if b"\0" in new:
                raise ValueError(f"TCCMN {off + 2 * o:#x}: NUL inside a name")
            used.add(off + 2 * o)
            new_offs.append((4 + 2 * n + len(body)) // 2)
            body += new + bytes(((len(new) + 2) & ~1) - len(new)) + rec[room:]
        new_size = 4 + 2 * n + len(body)
        if new_size > 0xFFFF:
            raise ValueError(f"TCCMN section {k}: {new_size} bytes")
        secs[k] = [len(out), new_size]
        out += struct.pack(f"<2H{n}H", new_size, n, *new_offs) + body
    out += bytes(-len(out) % 4)
    missing = set(texts) - used
    if missing:
        raise ValueError(f"TCCMN: no record name at {sorted(hex(m) for m in missing)}")
    if len(out) - len(dec) > TCCMN_GROW:
        raise ValueError(f"TCCMN grows {len(out) - len(dec)} bytes (bound {TCCMN_GROW})")
    for k, (o, s) in enumerate(secs):
        struct.pack_into("<2I", out, at + 8 * k, o, s)
    return bytes(out)


def _exe_in_place(doc, overrides):
    """bytes -> address of each EXE string whose English is written at its own (4-aligned) address."""
    out, written_to = {}, -1
    for e in doc["lines"]:
        a = int(e["id"].split("@")[1], 16)
        if e.get("status") == "unused" or a < written_to:
            continue
        written_to = a + e["max"]
        text = overrides.get(e["id"], e.get("en"))
        if text and a % 4 == 0:
            new = codec.sjis_encode(text)
            if len(new) + 1 <= e["max"]:
                out.setdefault(new, a)
    return out


ASM_REFS = {"lui@80027320+80027324"}  # tools/asm/text.asm repoints these (card title pad): leave them alone


def _reloc(name, data, base, foff, exe_words, ref, old, new, sid, log=None):
    """Point one reference (`ptr@A`, `lui@H+L`, `exe:` prefix = a word in the EXE) at `new` instead of `old`;
    `log` (WriteLog) records each word written into this file."""
    if name == "EXE" and ref in ASM_REFS:
        return
    kind, loc = ref.split("@")
    in_exe = kind.startswith("exe:") or name == "EXE"
    kind = kind.split(":")[-1]

    def word(a):
        if in_exe and name != "EXE":
            return exe_words.get(a, (None, None))[1]
        return struct.unpack_from("<I", data, a - base + foff)[0]

    def put(a, want, w):
        if in_exe and name != "EXE":
            if exe_words.get(a, (want, w)) != (want, w):
                raise ValueError(f"{sid}: {ref}: EXE word {a:08X} already moved by another overlay")
            exe_words[a] = (want, w)
        else:
            got = struct.unpack_from("<I", data, a - base + foff)[0]
            if got != want:
                raise ValueError(f"{sid}: {ref}: word {got:08X}, expected {want:08X}")
            struct.pack_into("<I", data, a - base + foff, w)
            if log is not None:
                log.wrote(a - base + foff, struct.pack("<I", w), f"{sid} {ref}")

    if kind == "ptr":
        a = int(loc, 16)
        put(a, old, new)
        return
    if kind != "lui":
        raise ValueError(f"{sid}: unknown reference {ref}")
    h, lo_at = (int(x, 16) for x in loc.split("+"))
    if in_exe and name != "EXE":
        raise ValueError(f"{sid}: {ref}: EXE code pair to an overlay string (relocate by hand)")
    lw = word(lo_at)
    op = lw >> 26
    hw = word(h)
    if hw >> 26 != 0xF or (hw & 0xFFFF) != _hi(old, op == 0x0D):
        raise ValueError(f"{sid}: {ref}: lui {hw:08X} does not give {old:08X}")
    if (lw & 0xFFFF) != (old & 0xFFFF):
        raise ValueError(f"{sid}: {ref}: low half {lw:08X} is not {old & 0xFFFF:04X}")
    if _hi(new, op == 0x0D) != hw & 0xFFFF:
        if not _lui_own(data, base, foff, ref):
            raise ValueError(f"{sid}: {ref}: shared lui {hw:08X} cannot reach {new:08X}")
        put(h, hw, (hw & 0xFFFF0000) | _hi(new, op == 0x0D))
    put(lo_at, lw, (lw & 0xFFFF0000) | (new & 0xFFFF))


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
