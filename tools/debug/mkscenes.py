"""Regenerate tools/debug/scenes.tsv: one scene per EVE script (each disc's own copy) plus the overlay screens.

  python -X utf8 tools/debug/mkscenes.py

Pokes per family come from tools/debug/evevars.py (v3.1 is the turn counter the talk scripts branch on):
FIE_C needs a turn its talks exist for, or the script ends at once. Hand-made scenes (HAND) are kept as listed.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/debug/scenes.tsv"
COLS = ["scene", "disc", "folder", "eve", "ovl", "frames", "poke", "note"]

# scene, disc, folder, eve, ovl, frames, poke, note
HAND = [
    ("title", 1, 0, "", 6, 11000, "", "title screen (OPENING reloaded)"),
    ("staff1", 1, 0, "", 7, 12000, "", "staff roll, disc 1"),
    ("staff3", 3, 2, "", 7, 12000, "", "staff roll, disc 3 (STAFF.CHM differs)"),
    ("zmap2", 2, 1, "", 1, 12000, "", "world map, first half"),
    ("zmap3", 3, 2, "", 1, 12000, "", "world map, second half (faction card first)"),
    ("tact", 2, 1, "", 3, 12000, "", "tactics battle"),
    ("kaku", 2, 1, "", 4, 12000, "", "KAKU duel battle"),
]

# family prefix -> (runs under ZMAP?, poke, frames)
FAMILY = {
    "A_00": (False, "", 12000),
    "E_00": (False, "v3.1=1,v3.2=1", 12000),
    "OMAKE": (False, "", 12000),
    "N": (False, "", 12500),
    "CHR_": (False, "v3.1=6", 12500),
    "REN_C_": (False, "v3.1=6,v3.2=1", 12500),
    "FIE_C_": (True, "v3.1=5", 13000),
    "TANSAKU": (True, "v3.1=5", 13000),
    "B_": (True, "", 13000),
    "C_": (True, "", 13000),
    "ZMAP1": (True, "", 13000),
}


def family(stem):
    for k in sorted(FAMILY, key=len, reverse=True):
        if stem.startswith(k):
            return FAMILY[k]
    raise SystemExit(f"no family for {stem}")


def main():
    rows = [list(map(str, r)) for r in HAND]
    for disc, folders in ((1, [0]), (2, [1]), (3, [2])):
        for folder in folders:
            for p in sorted((ROOT / f"work/disc{disc}/tree/EVENT{folder}").glob("*.EVE")):
                zmap, poke, frames = family(p.stem)
                rows.append([f"{p.stem.lower()}_{folder}", str(disc), str(folder), p.stem, "1" if zmap else "",
                             str(frames), poke, "ZMAP-run script" if zmap else "EVENT.BIN script"])
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(COLS) + "\n")
        for r in rows:
            assert len(r) == len(COLS), r
            fh.write("\t".join(r) + "\n")
    print(f"{len(rows)} scenes -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
