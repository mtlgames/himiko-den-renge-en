"""Find plain Shift-JIS text runs (with at least one kana) in game files.

    python -X utf8 tools/sjscan.py FILE... [--min 2] [--show 8] [--base HEX]

Prints, per file, the run count and samples as `offset (address) text`. With --base the RAM address of offset 0
is shown too (EXE: 0x8000F800, overlays: 0x800911B0).
"""
import argparse
import re
from pathlib import Path

# A double-byte SJIS char, or ASCII digits/punctuation inside a run.
CH = rb"(?:[\x81-\x9F\xE0-\xEF][\x40-\x7E\x80-\xFC])"
RUN = re.compile(CH + rb"(?:" + CH + rb"|[\x20-\x7E])*" + CH + rb"|" + CH)
KANA = re.compile(r"[぀-ヿ]")


def runs(data, minchars=2, kana=True):
    """(offset, text) of each run; kana=False also takes kanji-only runs (names, places: 鹿谷城)."""
    for m in RUN.finditer(data):
        try:
            s = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(s) >= minchars and (not kana or KANA.search(s)):
            yield m.start(), s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--min", type=int, default=2)
    ap.add_argument("--show", type=int, default=8)
    ap.add_argument("--base", type=lambda s: int(s, 16))
    a = ap.parse_args()
    for f in a.files:
        found = list(runs(Path(f).read_bytes(), a.min))
        print(f"== {f}: {len(found)} runs")
        for off, s in found[:a.show]:
            addr = f" ({a.base + off:08X})" if a.base is not None else ""
            print(f"  {off:06X}{addr} {s}")


if __name__ == "__main__":
    main()
