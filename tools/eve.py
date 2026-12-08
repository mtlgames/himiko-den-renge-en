"""EVE event-script parser (Himiko-den Renge). Format notes: docs/re/eve.md.

    python -X utf8 tools/eve.py dump FILE.EVE [--from OFF] [--count N]   # op listing with decoded text
    python -X utf8 tools/eve.py check [DIR ...]                         # parse every *.EVE, verify jumps
    python -X utf8 tools/eve.py text FILE.EVE                           # text ops only

The interpreter is in the EXE at 0x8002CB58 (low ops 0x00-0x1F, jump table 0x8002D5C4); ops 0x80-0xFF dispatch
through the EVENT.BIN overlay table at 0x800B9C9C. Argument codes: b = 1 byte, h = 2 bytes LE, w = 4 bytes,
E = expression ending in a 0x00 token, S = NUL-terminated raw string, T = NUL-terminated text (0x13 escapes the
next byte), J = 2-byte jump offset from the start of the file.
"""
import argparse
import sys
from pathlib import Path

# Low ops (top level only; they cannot be called inside an expression).
LOW = {
    0x00: "",     # end / return to caller
    0x01: "EJ",   # if not expr: goto J
    0x02: "",     # yield
    0x03: "E",    # return expr (pops the call stack, skips the caller's J)
    0x04: "",     # return (pops the call stack)
    0x05: "EJ",   # same handler as 0x01
    0x06: "J",    # goto
    0x07: "J",    # call
    0x08: "",     # nop
    0x11: "V", 0x12: "V", 0x13: "V", 0x14: "V",  # variable bank 0-3: E index, assign op, [E]
}
for _op in list(range(0x09, 0x11)) + list(range(0x15, 0x20)):
    LOW[_op] = ""  # yield (handler 0x8002CBFC)

# High ops 0x80-0xFF (EVENT.BIN handler table). 0xD0-0xED are unused (shared no-op handler).
HIGH = {
    0x80: "h", 0x81: "h", 0x82: "h", 0x83: "h", 0x84: "b", 0x85: "T", 0x86: "", 0x87: "EbS",
    0x88: "b", 0x89: "h", 0x8A: "", 0x8B: "h", 0x8C: "b", 0x8D: "bh", 0x8E: "", 0x8F: "b",
    0x90: "h", 0x91: "", 0x92: "E", 0x93: "", 0x94: "hh", 0x95: "E", 0x96: "h", 0x97: "E",
    0x98: "EhE", 0x99: "b", 0x9A: "hhh", 0x9B: "EEEEEE", 0x9C: "", 0x9D: "hbh", 0x9E: "b", 0x9F: "S",
    0xA0: "hhbS", 0xA1: "hhhbS", 0xA2: "hhEEE", 0xA3: "EEEEEbb", 0xA4: "hhEEEE", 0xA5: "hb", 0xA6: "hhh",
    0xA7: "hb", 0xA8: "hhh", 0xA9: "hEEEE", 0xAA: "bb", 0xAB: "bb", 0xAC: "bb", 0xAD: "hEEE", 0xAE: "hEE",
    0xAF: "", 0xB0: "hhhhhS", 0xB1: "h", 0xB2: "EE", 0xB3: "Ehhhh", 0xB4: "hEE", 0xB5: "hE", 0xB6: "hh",
    0xB7: "EhhhS", 0xB8: "Eh", 0xB9: "E", 0xBA: "hEEE", 0xBB: "Ehhh", 0xBC: "hh", 0xBD: "EE", 0xBE: "Eb",
    0xBF: "E", 0xC0: "hhhSSS", 0xC1: "hS", 0xC2: "hb", 0xC3: "EE", 0xC4: "Ehh", 0xC5: "EE", 0xC6: "h",
    0xC7: "h", 0xC8: "", 0xC9: "", 0xCA: "h", 0xCB: "h", 0xCC: "b", 0xCD: "bS", 0xCE: "b", 0xCF: "EE",
    0xEE: "b", 0xEF: "", 0xF0: "bb", 0xF1: "b", 0xF2: "b", 0xF3: "bhhbbb", 0xF4: "bEE", 0xF5: "SE",
    0xF6: "", 0xF7: "b", 0xF8: "b", 0xF9: "b", 0xFA: "b", 0xFB: "E", 0xFC: "", 0xFD: "", 0xFE: "b",
    0xFF: "E",
}
for _op in range(0xD0, 0xEE):
    HIGH[_op] = ""  # shared handler 0x800A2780: clears the run flag at 0x8002D490 (stop), no arguments

# ZMAP.BIN (world map) runs its scripts (ZMAP1.EVE) through a second copy of the interpreter (EXE 0x8002DB30,
# readers +0xFD8) with its own table at 0x800C9A6C. Ops 0x80-0x9F match EVENT.BIN; the rest differ.
HIGH_ZMAP = {c: s for c, s in HIGH.items() if c < 0xA0}
HIGH_ZMAP.update({c: "" for c in range(0xA0, 0x100)})  # shared stop handler 0x800B728C unless listed below
HIGH_ZMAP.update({
    0xC6: "h", 0xC7: "h", 0xCA: "h", 0xCB: "h", 0xCC: "b", 0xCE: "EE", 0xCF: "EE", 0xD0: "bbb", 0xD4: "b",
    0xD5: "hh", 0xEE: "b", 0xF0: "bb", 0xF1: "b", 0xF2: "b", 0xF3: "bhhbbb", 0xF4: "bEE", 0xF5: "SE",
    0xF7: "b", 0xF8: "b", 0xF9: "b", 0xFB: "E", 0xFE: "b", 0xFF: "E",
})
DIALECTS = {"event": HIGH, "zmap": HIGH_ZMAP}


def dialect_for(path):
    """ZMAP*.EVE run under ZMAP.BIN; every other script under EVENT.BIN."""
    return "zmap" if Path(path).name.upper().startswith("ZMAP") else "event"

# Single-byte text codes -> Shift-JIS, from the EXE table at 0x8002D644 (index = byte - 0x40), bytes 0x40-0x7F
# and 0xA0-0xDF. Bytes 0x80-0x9F and 0xE0-0xFF are Shift-JIS lead bytes; bytes < 0x40 are control codes.
KANA = ("！？女…‥でをがぎだげごゃゅょっ見あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわんばぱ"
        "　。「」、・ダバビブベボャュョッーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワンどず")
assert len(KANA) == 128
BYTE2CH = {b: KANA[b - 0x40] for b in range(0x40, 0x80)}
BYTE2CH.update({b: KANA[b - 0xA0 + 0x40] for b in range(0xA0, 0xE0)})


class ParseError(Exception):
    pass


class Reader:
    def __init__(self, data, pos=0, dialect="event"):
        self.d, self.p = data, pos
        self.high = DIALECTS[dialect]

    def byte(self):
        if self.p >= len(self.d):
            raise ParseError(f"read past end at {self.p:#x}")
        b = self.d[self.p]
        self.p += 1
        return b

    def h(self):
        return self.byte() | self.byte() << 8

    def cstr(self):
        start = self.p
        while self.byte() != 0:
            pass
        return self.d[start:self.p - 1]

    def text(self):
        start = self.p
        if self.d[start] == 0x1F and self.d[start + 3] == 0:  # English build: bank reference `1F lo hi 00`
            self.p += 4                                        # (tools/insert.py, docs/re/engine.md)
            return self.d[start:start + 3]
        while True:
            b = self.byte()
            if b == 0:
                return self.d[start:self.p - 1]
            if b == 0x13 or 0x80 <= b < 0xA0 or b >= 0xE0:
                self.byte()


# Expression parser: mirrors the EXE's recursive descent (0x8002CD9C ... 0x8002D294). Each level takes the
# current token and returns the next one, already consumed. A top-level expression ends at a 0x00 token.
def expr_top(r, calls):
    tok = r.byte()
    while True:
        before = r.p
        tok = e_logic(r, tok, calls)
        if tok == 0:
            return
        if r.p == before:  # the EXE would spin here: a token that no level accepts
            raise ParseError(f"stuck expression token {tok:02X} at {r.p - 1:#x}")


def e_logic(r, tok, calls):  # 0x26 xor, 0x27 and, 0x28 or (one per call; the caller loops)
    tok = e_cmp(r, tok, calls)
    if tok in (0x26, 0x27, 0x28):
        tok = e_cmp(r, r.byte(), calls)
    return tok


def e_cmp(r, tok, calls):  # 0x29 == 0x2A < 0x2B > 0x2C <= 0x2D >= 0x2E !=
    tok = e_add(r, tok, calls)
    if 0x29 <= tok <= 0x2E:
        tok = e_add(r, r.byte(), calls)
    return tok


def e_add(r, tok, calls):  # 0x20 + 0x21 -
    tok = e_mod(r, tok, calls)
    while tok in (0x20, 0x21):
        tok = e_mod(r, r.byte(), calls)
    return tok


def e_mod(r, tok, calls):  # 0x30 %
    tok = e_mul(r, tok, calls)
    if tok == 0x30:
        tok = e_call(r, r.byte(), calls)
    return tok


def e_mul(r, tok, calls):  # 0x22 * 0x23 /
    tok = e_call(r, tok, calls)
    if tok in (0x22, 0x23):
        tok = e_call(r, r.byte(), calls)
    return tok


def e_call(r, tok, calls):  # an op >= 0x80 used as a function
    tok = e_paren(r, tok, calls)
    if tok & 0x80:
        r.p -= 1
        calls.append(parse_op(r, inline=True))
        tok = r.byte()
    return tok


def e_paren(r, tok, calls):  # 0x24 ( expr ) - the closing token is consumed and dropped
    tok = e_prim(r, tok, calls)
    if tok == 0x24:
        e_logic(r, r.byte(), calls)
        tok = r.byte()
    return tok


def e_prim(r, tok, calls):
    if tok == 0x21:  # unary minus
        return e_call(r, r.byte(), calls)
    if tok == 0x10:  # 16-bit immediate
        r.h()
        return r.byte()
    if 0x11 <= tok <= 0x1F:  # variable[(tok-0x11)*256 + index]; terminator after the index is dropped
        e_logic(r, r.byte(), calls)
        return r.byte()
    return tok


class Op:
    __slots__ = ("off", "end", "code", "args", "text", "jumps", "calls", "strs")

    def __init__(self, off, code):
        self.off, self.code, self.end = off, code, off
        self.args, self.text, self.jumps, self.calls = [], None, [], []
        self.strs = []  # (offset, bytes) of each S argument


def parse_op(r, inline=False):
    op = Op(r.p, r.byte())
    c = op.code
    if c < 0x80:
        if inline or c not in LOW:
            raise ParseError(f"invalid op {c:02X} at {op.off:#x}")
        spec = LOW[c]
    else:
        spec = r.high[c]
    if spec == "V":
        expr_top(r, op.calls)
        how = r.byte()
        op.args.append(how)
        if how not in (0x1E, 0x1F):
            expr_top(r, op.calls)
    else:
        for a in spec:
            if a == "b":
                op.args.append(r.byte())
            elif a == "h":
                op.args.append(r.h())
            elif a == "w":
                op.args.append(r.h() | r.h() << 16)
            elif a == "E":
                expr_top(r, op.calls)
            elif a == "S":
                at = r.p
                op.args.append(r.cstr())
                op.strs.append((at, op.args[-1]))
            elif a == "T":
                op.text = (r.p, r.text())
            elif a == "J":
                op.jumps.append((r.p, r.h()))
    op.end = r.p
    return op


def parse(data, dialect="event"):
    r = Reader(data, dialect=dialect)
    ops = []
    while r.p < len(data):
        ops.append(parse_op(r))
    return ops


def decode(raw):
    """EVE text bytes -> readable string; control codes as {XX}."""
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if b == 0x13:
            out.append("{13:%02X}" % raw[i + 1])
            i += 2
        elif b in BYTE2CH:
            out.append(BYTE2CH[b])
            i += 1
        elif b < 0x40:
            out.append("\n" if b == 0x0D else "{%02X}" % b)
            i += 1
        else:
            try:
                out.append(raw[i:i + 2].decode("cp932"))
            except UnicodeDecodeError:
                out.append("{%02X%02X}" % (raw[i], raw[i + 1]))
            i += 2
    return "".join(out)


def check_file(path):
    data = Path(path).read_bytes()
    ops = parse(data, dialect_for(path))
    starts = {o.off for o in ops}
    bad = []
    for o in ops:
        for at, tgt in o.jumps:
            if tgt not in starts:
                bad.append(f"jump at {at:#x} -> {tgt:#x} not an op start")
    return ops, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dump", "check", "text"])
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--from", dest="frm", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--count", type=int, default=10 ** 9)
    a = ap.parse_args()
    if a.cmd == "check":
        roots = a.paths or [str(Path(__file__).resolve().parent.parent / "work")]
        files = sorted({p for root in roots for p in Path(root).rglob("*.EVE")}, key=str)
        nfail = nops = ntext = 0
        for f in files:
            try:
                ops, bad = check_file(f)
            except ParseError as e:
                print(f"FAIL {f}: {e}")
                nfail += 1
                continue
            nops += len(ops)
            ntext += sum(1 for o in ops if o.text)
            for b in bad[:3]:
                print(f"JUMP {f}: {b}")
            nfail += bool(bad)
        print(f"{len(files)} files, {nops} ops, {ntext} text ops, {nfail} failing")
        return 1 if nfail else 0
    data = Path(a.paths[0]).read_bytes()
    ops = parse(data, dialect_for(a.paths[0]))
    shown = 0
    for o in ops:
        if o.off < a.frm or shown >= a.count:
            continue
        if a.cmd == "text" and not o.text:
            continue
        shown += 1
        extra = ""
        if o.text:
            extra = " " + decode(o.text[1]).replace("\n", "/")
        args = " ".join(x.decode("cp932", "replace") if isinstance(x, bytes) else f"{x:X}" for x in o.args)
        jumps = " ".join(f"->{t:#x}" for _, t in o.jumps)
        print(f"{o.off:05X} {o.code:02X} {args} {jumps}{extra}".rstrip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
