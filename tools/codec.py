"""Text codecs for the two Japanese text forms in Himiko-den Renge (docs/re/eve.md, docs/re/text.md).

EVE text (op 85 T, choice strings of 87/C0, F5): single bytes 0x40-0x7F and 0xA0-0xDF are table kana, other bytes
>= 0x80 lead a Shift-JIS pair, bytes < 0x40 pass through to the renderer. Readable form:
  `\\n` = 0x0D (new line), `{wait}` = 0x15 (end of box), `{XX}` = any other byte < 0x20, ASCII 0x20-0x3F literal,
  `13 xx` escape = the ASCII letter or half-width katakana it draws (else `{13:XX}`), `[XX]` = a byte that is not
  a valid character (kept so it roundtrips).
  The same kana can be a table byte or a Shift-JIS pair; the table byte is canonical and `wide` lists the character
  indices written as pairs (ranges "3-5,9"), so encode(decode(b)) == b exactly.

Plain Shift-JIS (EXE and overlay C strings): ASCII 0x20-0x7E literal except `{ } [ ]` (written `{7B}` ...), 0x0D =
`\\n`, other bytes < 0x20 as `{XX}`, half-width katakana A1-DF literal, pairs via cp932, invalid bytes `[XX]`.
"""
import re

KANA = ("！？女…‥でをがぎだげごゃゅょっ見あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわんばぱ"
        "　。「」、・ダバビブベボャュョッーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワンどず")
assert len(KANA) == 128
BYTE2CH = {b: KANA[b - 0x40] for b in range(0x40, 0x80)}
BYTE2CH.update({b: KANA[b - 0xA0 + 0x40] for b in range(0xA0, 0xE0)})
CH2BYTE = {}
for _b, _c in BYTE2CH.items():
    CH2BYTE.setdefault(_c, _b)
assert len(CH2BYTE) == 128

NAMES = {0x15: "wait"}
NAME2BYTE = {v: k for k, v in NAMES.items()}
TOKEN = re.compile(r"\{(\w+)(?::([0-9A-F]{2}))?\}|\[([0-9A-F]{2})\]")


def _pair(raw, i):
    """Shift-JIS pair at raw[i] -> char if it decodes and re-encodes to the same bytes, else None."""
    pair = bytes(raw[i:i + 2])
    if len(pair) < 2:
        return None
    try:
        ch = pair.decode("cp932")
    except UnicodeDecodeError:
        return None
    return ch if len(ch) == 1 and ch.encode("cp932") == pair else None


def _halfwidth(b):
    return bytes([b]).decode("cp932") if 0xA1 <= b <= 0xDF else None


def _ctrl(b):
    if b == 0x0D:
        return "\n"
    return "{%s}" % NAMES.get(b, "%02X" % b)


def ranges(idx):
    out, idx = [], sorted(idx)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        out.append(str(idx[i]) if i == j else f"{idx[i]}-{idx[j]}")
        i = j + 1
    return ",".join(out)


def unranges(s):
    out = set()
    for part in filter(None, (s or "").split(",")):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def eve_decode(raw):
    """EVE text bytes -> (text, wide ranges string)."""
    out, wide, i = [], [], 0
    pos = 0  # character index in the output

    def put(s):
        nonlocal pos
        out.append(s)
        pos += len(s)

    while i < len(raw):
        b = raw[i]
        if b == 0x13 and i + 1 < len(raw):
            x = raw[i + 1]
            ch = chr(x) if (0x41 <= x <= 0x5A or 0x61 <= x <= 0x7A) else _halfwidth(x)
            put(ch if ch else "{13:%02X}" % x)
            i += 2
        elif b < 0x20:
            put(_ctrl(b))
            i += 1
        elif b < 0x40:
            put(chr(b))
            i += 1
        elif b in BYTE2CH:
            put(BYTE2CH[b])
            i += 1
        else:
            ch = _pair(raw, i)
            if ch is None:
                put("[%02X]" % b)
                i += 1
                continue
            if ch in CH2BYTE:
                wide.append(pos)
            put(ch)
            i += 2
    return "".join(out), ranges(wide)


def eve_encode(text, wide=""):
    wide = unranges(wide)
    out, i = bytearray(), 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if m:
            name, arg, raw = m.groups()
            if raw:
                out.append(int(raw, 16))
            elif name == "13" and arg:
                out += bytes([0x13, int(arg, 16)])
            elif name in NAME2BYTE and not arg:
                out.append(NAME2BYTE[name])
            elif re.fullmatch(r"[01][0-9A-F]", name) and not arg:
                out.append(int(name, 16))
            else:
                raise ValueError(f"unknown token {m.group()!r} at {i} in {text!r}")
            i = m.end()
            continue
        ch = text[i]
        o = ord(ch)
        if ch == "\n":
            out.append(0x0D)
        elif 0x20 <= o < 0x40:
            out.append(o)
        elif 0x41 <= o <= 0x5A or 0x61 <= o <= 0x7A:
            out += bytes([0x13, o])
        elif 0xFF61 <= o <= 0xFF9F:
            out += bytes([0x13]) + ch.encode("cp932")
        elif ch in CH2BYTE and i not in wide:
            out.append(CH2BYTE[ch])
        else:
            try:
                enc = ch.encode("cp932")
            except UnicodeEncodeError:
                raise ValueError(f"unencodable {ch!r} at {i} in {text!r}") from None
            if len(enc) != 2:
                raise ValueError(f"no EVE form for {ch!r} at {i} in {text!r}")
            out += enc
        i += 1
    return bytes(out)


SJIS_ESC = set(b"{}[]")


def sjis_decode(raw):
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if b < 0x20:
            out.append(_ctrl(b))
            i += 1
        elif b < 0x7F and b not in SJIS_ESC:
            out.append(chr(b))
            i += 1
        elif b < 0x7F:
            out.append("{%02X}" % b)
            i += 1
        elif _halfwidth(b):
            out.append(_halfwidth(b))
            i += 1
        else:
            ch = _pair(raw, i)
            if ch is None:
                out.append("[%02X]" % b)
                i += 1
            else:
                out.append(ch)
                i += 2
    return "".join(out)


def sjis_encode(text):
    out, i = bytearray(), 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if m:
            name, arg, raw = m.groups()
            if raw:
                out.append(int(raw, 16))
            elif name in NAME2BYTE and not arg:
                out.append(NAME2BYTE[name])
            elif re.fullmatch(r"[0-7][0-9A-F]", name) and not arg:
                out.append(int(name, 16))
            else:
                raise ValueError(f"unknown token {m.group()!r} at {i} in {text!r}")
            i = m.end()
            continue
        ch = text[i]
        if ch == "\n":
            out.append(0x0D)
        else:
            try:
                out += ch.encode("cp932")
            except UnicodeEncodeError:
                raise ValueError(f"unencodable {ch!r} at {i} in {text!r}") from None
        i += 1
    return bytes(out)


def sjis_valid(raw, controls=b"\x09\x0a\x0d\x10\x11\x12\x13\x14\x15"):
    """True if raw is entirely printable ASCII, allowed controls, half-width kana and valid pairs."""
    i = 0
    while i < len(raw):
        b = raw[i]
        if b < 0x20:
            if b not in controls:
                return False
            i += 1
        elif b < 0x7F:
            i += 1
        elif _halfwidth(b):
            i += 1
        elif _pair(raw, i):
            i += 2
        else:
            return False
    return True


JP = re.compile(r"[぀-ヿ一-鿿＀-￯　-〿]")
