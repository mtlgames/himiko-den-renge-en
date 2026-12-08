"""Save editor for Himiko-den: Renge memory cards (phase 2 debug tool).

  python -X utf8 tools/debug/save.py info CARD.mcd
  python -X utf8 tools/debug/save.py check CARD.mcd                      exit 1 on a bad sum
  python -X utf8 tools/debug/save.py set CARD.mcd OUT.mcd [--slot N] [--var I=V].. [--field NAME=V].. [--byte OFF=V]..

A save (directory name BISLPS-01890 + 2-digit slot, one 8 KiB block) holds, after the 0x200-byte title/icon
frames, a small record header at block+0x200 (in-game date and castle as SJIS text) and two copies of the game
image at block+0x280 and block+0xB80, each 0x898 bytes followed by one byte: the sum of the image mod 256. The
EXE load routine (0x8001315C) copies the image into the globals; fields are in tools/debug/save_layout.tsv
(docs/re/flow.md). `set` edits both copies and rewrites both sums. Start from a game-written card: the warp scene
evmode7 (EVENT.BIN save screen) writes one to work/qa/warp/evmode7/memcard1.mcd.
Test that an edited card loads: tools/debug/warp.py load2 --sav OUT.mcd (asserts no "load failed" message).
"""
import argparse
import csv
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = ROOT / "tools/debug/save_layout.tsv"
BLOCK = 0x2000
PRODUCT = b"BISLPS-01890"
IMAGES = (0x280, 0xB80)   # offsets in the block of the two image copies
SIZE = 0x898              # image length; the sum byte follows


def layout():
    with open(LAYOUT, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    return {r["name"]: (int(r["off"], 16), int(r["size"], 16) if r["size"].startswith("0x") else int(r["size"]),
                        r["type"]) for r in rows}


def saves(card):
    """(slot, block number) for every game save on the card."""
    out = []
    for i in range(1, 16):
        fr = card[i * 128:(i + 1) * 128]
        if fr[0] & 0xF0 == 0x50 and fr[0] & 0x0F == 1 and fr[10:22] == PRODUCT:
            out.append((fr[22:24].decode("ascii", "replace"), i))
    return out


def sums_ok(card, blk):
    base = blk * BLOCK
    return [sum(card[base + o:base + o + SIZE]) % 256 == card[base + o + SIZE] for o in IMAGES]


def pick(card, slot):
    found = saves(card)
    if not found:
        sys.exit("no Himiko-den save on this card")
    if slot is None:
        return found[0][1]
    for s, b in found:
        if s == f"{slot:02d}":
            return b
    sys.exit(f"no save in slot {slot:02d}; slots: {[s for s, _ in found]}")


def cmd_info(card, a):
    lay = layout()
    for slot, blk in saves(card):
        base = blk * BLOCK
        title = card[base + 4:base + 68].split(b"\0")[0].decode("cp932", "replace")
        img = card[base + IMAGES[0]:base + IMAGES[0] + SIZE]
        same = img == card[base + IMAGES[1]:base + IMAGES[1] + SIZE]
        print(f"slot {slot} block {blk}: {title}")
        print(f"  header {card[base + 0x204:base + 0x220].rstrip(b'\0').decode('cp932', 'replace')!r}"
              f"  sums ok {sums_ok(card, blk)}  copies identical {same}")
        ov = struct.unpack_from("<h", img, lay["overlay"][0])[0]
        print(f"  overlay {ov}  disc {img[lay['disc'][0]]}")
        vo = lay["vars"][0]
        nz = [(i, struct.unpack_from("<h", img, vo + 2 * i)[0]) for i in range(256)]
        print("  vars (bank 0, nonzero):", " ".join(f"{i}={v}" for i, v in nz if v) or "none")
    return 0


def cmd_check(card, a):
    bad = [(s, b) for s, b in saves(card) if not all(sums_ok(card, b))]
    for s, b in bad:
        print(f"slot {s} block {b}: bad sum {sums_ok(card, b)}")
    print("ok" if not bad else f"{len(bad)} bad")
    return 1 if bad else 0


def cmd_set(card, a):
    card = bytearray(card)
    lay = layout()
    blk = pick(card, a.slot)
    base = blk * BLOCK
    edits = []  # (offset in image, bytes)
    for item in a.var or []:
        i, v = item.split("=")
        edits.append((lay["vars"][0] + 2 * int(i, 0), struct.pack("<h", int(v, 0))))
    for item in a.field or []:
        name, v = item.split("=")
        if name not in lay:
            sys.exit(f"unknown field {name}; see {LAYOUT}")
        off, size, typ = lay[name]
        fmt = {"u8": "<B", "s16": "<h", "u16": "<H"}.get(typ)
        if not fmt:
            sys.exit(f"field {name} is {typ}: edit it with --byte")
        edits.append((off, struct.pack(fmt, int(v, 0))))
    for item in a.byte or []:
        off, v = item.split("=")
        edits.append((int(off, 0), bytes([int(v, 0) & 0xFF])))
    for off, data in edits:
        if not (0 <= off and off + len(data) <= SIZE):
            sys.exit(f"offset {off:#x} outside the image (0..{SIZE:#x})")
        for o in IMAGES:
            card[base + o + off:base + o + off + len(data)] = data
    for o in IMAGES:
        card[base + o + SIZE] = sum(card[base + o:base + o + SIZE]) % 256
    if a.bad_sum:  # test only: break the first copy's sum to see the game's reaction
        card[base + IMAGES[0] + SIZE] ^= 0xFF
    Path(a.out).write_bytes(card)
    print(f"{len(edits)} edits -> {a.out} (block {blk})")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["info", "check", "set"])
    ap.add_argument("card")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--slot", type=int)
    ap.add_argument("--var", action="append", help="I=V: EVE variable 0.I (bank 0, s16)")
    ap.add_argument("--field", action="append", help="NAME=V for a scalar field of save_layout.tsv")
    ap.add_argument("--byte", action="append", help="OFF=V: one byte at an image offset")
    ap.add_argument("--bad-sum", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    card = Path(a.card).read_bytes()
    if len(card) != 0x20000 or card[:2] != b"MC":
        sys.exit(f"{a.card}: not a 128 KiB PS1 memory card image")
    if a.cmd == "set" and not a.out:
        ap.error("set needs OUT")
    return {"info": cmd_info, "check": cmd_check, "set": cmd_set}[a.cmd](card, a)


if __name__ == "__main__":
    sys.exit(main())
