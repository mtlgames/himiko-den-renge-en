"""Warp to scenes from a cold boot (phase 2 debug tool).

  python -X utf8 tools/debug/warp.py SCENE [SCENE..] | --all | --kind eve [--jobs 4] [--build] [--state]

Each scene in tools/debug/scenes.tsv boots its disc cold, starts New Game (tools/routes/newgame.txt) and, when the
title hands over to EVENT.BIN, swaps in the scene's EVE script or overlay (tools/debug/warp.lua). The run must log
"loaded": the script buffer (or overlay code) in RAM matches the file on disc. Output per scene in
work/qa/warp/<scene>/ (shots every 300 frames, after.png = sheet of the frames after the warp), a summary in
work/qa/warp/summary.tsv; --state also saves work/states/<scene>.sstate at the end of the run.
Exit 0 when every scene loaded, 1 otherwise.
"""
import argparse
import csv
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCENES = ROOT / "tools/debug/scenes.tsv"
COLS = ["scene", "disc", "folder", "eve", "ovl", "frames", "poke", "press", "sav", "note"]
OVL_BASE = 0x800911B0
OVL_FILES = {0: "EVENT.BIN", 1: "ZMAP.BIN", 3: "TACT.BIN", 4: "KAKU.BIN", 6: "OPENING.BIN", 7: "STAFF.BIN"}
EXE_OVL_TABLE = 0x800528A8 - 0x8000F800  # name[32] + entry, 36 bytes each


def load_scenes():
    rows = []
    with open(SCENES, encoding="utf-8", newline="") as fh:
        for r in csv.reader(fh, delimiter="\t"):
            if not r or r[0].startswith("#"):
                continue
            if len(r) != len(COLS):
                sys.exit(f"{SCENES}: row {r[0]!r} has {len(r)} columns, want {len(COLS)}")
            if r[0] == "scene":
                continue
            rows.append(dict(zip(COLS, r)))
    return rows


def cue(disc, build):
    name = f"Himiko-den - Renge (Japan) (Disc {disc}).cue"
    p = (ROOT / "build" / name) if build else (ROOT / "rom" / name)
    if not p.exists():
        sys.exit(f"missing {p}")
    return p


class Tree:
    """The disc's files: work/discN/tree, or with --build the build's copy (build/stage/discN/ for edited files)."""

    def __init__(self, disc, build):
        self.orig = ROOT / f"work/disc{disc}/tree"
        self.stage = ROOT / "build/stage" / f"disc{disc}" if build else None

    def __truediv__(self, rel):
        if self.stage and (self.stage / rel).is_file():
            return self.stage / rel
        return self.orig / rel

    def glob(self, pat):
        return self.orig.glob(pat)


def lua_str(s):
    return "'" + s.replace("\\", "/").replace("'", "") + "'"


def overlay_entry(tree, ovl):
    exe = next(tree.glob("SLPS_*"))
    d = exe.read_bytes()
    return struct.unpack_from("<I", d, EXE_OVL_TABLE + ovl * 36 + 32)[0]


def run(sc, args):
    disc = int(sc["disc"])
    frames = args.frames or int(sc["frames"])
    # wall-clock limit: ~10 fps floor, since 6 parallel jobs run well under 60 fps
    timeout = max(400, frames // 10)
    tree = Tree(disc, args.build)
    out = ROOT / "work/qa" / args.root / (args.as_ or sc["scene"])
    # No eve and no ovl: a load scene. The route loads the card's first save; the poke column is then what must
    # hold in RAM after the load (warp.lua EXPECT), not something to write.
    # No card either: a title scene. Cold boot to the title logo (tools/routes/title.txt), then the PRESS route.
    title = not sc["eve"] and not sc["ovl"] and not sc["sav"]
    load = not sc["eve"] and not sc["ovl"] and not title
    route = "title.txt" if title else "loadgame.txt" if load else "newgame.txt"
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), args.cue or str(cue(disc, args.build)),
           "--out", str(out), "--route", str(ROOT / "tools/routes" / route),
           "--frames", str(frames), "--mash", str(args.mash), "--mash-key", "circle",
           "--shot-every", str(args.shot_every), "--timeout", str(timeout), "--script", str(ROOT / "tools/debug/warp.lua"),
           "--var", f"DISC={int(sc['folder'])}"]
    zmap_script = sc["eve"] and sc["ovl"] == "1"
    if zmap_script:
        # A script ZMAP.BIN runs: warp to the world map, then warp.lua copies the file into ZMAP's buffer.
        f = tree / f"EVENT{sc['folder']}/{sc['eve']}.EVE"
        m = re.match(r"FIE_C_(\d+)$", sc["eve"])
        cmd += ["--var", f"ZFILE={lua_str(str(f))}", "--var", f"ZKIND={2 if m else 1}"]
        if m:
            cmd += ["--var", f"ZIDX={int(m.group(1))}"]
    elif sc["eve"]:
        f = tree / f"EVENT{sc['folder']}/{sc['eve']}.EVE"
        head = f.read_bytes()[:16].hex().upper()
        cmd += ["--var", f"EVE={lua_str(sc['eve'])}", "--var", f"HEAD={lua_str(head)}"]
    if sc["ovl"]:
        ovl = int(sc["ovl"])
        entry = overlay_entry(tree, ovl)
        code = (tree / OVL_FILES[ovl]).read_bytes()
        off = entry - OVL_BASE
        cmd += ["--var", f"OVL={ovl}", "--var", f"OVLHEAD={lua_str(code[off:off + 16].hex().upper())}",
                "--var", f"OVLHEAD_AT={entry:#x}"]
    if title:
        cmd += ["--var", "TITLEAT=8800"]
    elif load:
        cmd += ["--var", "LOADGAME=true", "--var", f"EXPECT={lua_str(sc['poke'])}"]
    elif sc["poke"]:
        cmd += ["--var", f"POKE={lua_str(sc['poke'])}"]
    if args.state:
        cmd += ["--state-out", str(ROOT / "work/states" / f"{sc['scene']}.sstate")]
    # Always pass a card: the game's writes land in <out>/memcard1.mcd and the file given is never written. With no
    # --sav the emulator's own tools/pcsx/memcard1.mcd is used and kept: E_00's clear-save screen once saved to it,
    # and every New Game scene after that booted differently (the intro no longer skipped). memcard2.mcd is the
    # emulator's blank card (port 2 is never used).
    card = args.sav or (sc["sav"] and str(ROOT / sc["sav"])) or str(ROOT / "tools/pcsx/memcard2.mcd")
    if card:
        cmd += ["--sav", card]
    if sc["press"]:
        cmd += ["--var", f"PRESS={lua_str(sc['press'])}"]
    for x in args.probe or []:  # extra hook scripts, e.g. tools/lua/probe_words.lua
        cmd += ["--script", str(ROOT / x)]
    for x in args.var or []:
        cmd += ["--var", x]
    if args.debugger:
        cmd += ["--debugger"]
    out.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".out"), "w", encoding="utf-8") as log:
        rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
    text = (out / "log.txt").read_text(encoding="utf-8", errors="replace") if (out / "log.txt").exists() else ""
    warp = re.search(r"^warp f(\d+)", text, re.M)
    loaded = re.search(r"^loaded f(\d+)", text, re.M)
    if warp:
        subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/sheet.py"), str(out),
                         "--from", warp.group(1), "--out", str(out / "after.png")],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok = rc == 0 and bool(loaded) and (not zmap_script or "zmap script f" in text)
    return [sc["scene"], "ok" if ok else "FAIL", str(rc), warp.group(1) if warp else "",
            loaded.group(1) if loaded else ""]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--kind", choices=["eve", "ovl"], help="only scenes of this kind (with --all)")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--frames", type=int, help="override every scene's frame count")
    ap.add_argument("--build", action="store_true", help="warp on build/ discs instead of rom/")
    ap.add_argument("--cue", help="boot this .cue instead (an experiment image; files still from rom/ or --build)")
    ap.add_argument("--state", action="store_true", help="save work/states/<scene>.sstate at the end")
    ap.add_argument("--sav", help="PS1 memory card for slot 1 (overrides the scene's sav column)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--probe", action="append", help="extra --script for emu.py (repo-relative), repeatable")
    ap.add_argument("--var", action="append", help="extra --var for emu.py, repeatable")
    ap.add_argument("--mash", type=int, default=40, help="press circle every N frames (emu.py --mash)")
    ap.add_argument("--shot-every", type=int, default=300)
    ap.add_argument("--debugger", action="store_true", help="emu.py --debugger (interpreter; probes with breakpoints)")
    ap.add_argument("--as", dest="as_", help="output dir name under work/qa/warp (one scene; for trying --var PRESS=..."
                    " variants side by side); not written to summary.tsv")
    ap.add_argument("--root", default="warp", help="output root under work/qa (default warp; the screen tour uses"
                    " tour for the build and tour_jp for the original)")
    args = ap.parse_args()
    rows = load_scenes()
    if args.list:
        for r in rows:
            print("\t".join(r[c] for c in COLS))
        return 0
    by = {r["scene"]: r for r in rows}
    if args.all:
        todo = [r for r in rows if not args.kind or bool(r["eve"]) == (args.kind == "eve")]
    else:
        missing = [s for s in args.scenes if s not in by]
        if missing:
            sys.exit(f"unknown scene(s): {missing}; see --list")
        todo = [by[s] for s in args.scenes]
    if not todo:
        ap.error("no scenes: name some, or --all")
    if args.as_:
        if len(todo) != 1:
            ap.error("--as takes one scene")
        r = run(todo[0], args)
        print("\t".join(r))
        return 0 if r[1] == "ok" else 1
    with ThreadPoolExecutor(args.jobs) as ex:
        res = list(ex.map(lambda s: run(s, args), todo))
    summ = ROOT / "work/qa" / args.root / "summary.tsv"
    old = {}
    if summ.exists():
        for line in summ.read_text(encoding="utf-8").splitlines()[1:]:
            old[line.split("\t")[0]] = line
    for r in res:
        old[r[0]] = "\t".join(r)
        print("\t".join(r))
    summ.write_text("scene\tresult\temu_exit\twarp_frame\tloaded_frame\n" + "\n".join(old[k] for k in sorted(old))
                    + "\n", encoding="utf-8")
    bad = [r[0] for r in res if r[1] != "ok"]
    print(f"{len(res) - len(bad)}/{len(res)} ok" + (f"; failed: {' '.join(bad)}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
