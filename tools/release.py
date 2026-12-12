"""release.py: build, gate, patch and zip a release ($SKILL references/pipeline.md §Release). Stops at the first failure.

    python -X utf8 tools/release.py [--version 1.0] [--force] [--skip-smoke]

Steps:
  1. rom check, normal build (build.py, no --marker/--qa, INSERT_* debug env unset = debug tool off), tests (check.py)
  2. smoke boot of the built disc 1 ($SKILL/scripts/emu.py --smoke)
  3. leftover Japanese in EXE/overlays (tools/jpleft.py)
  4. qa_gate check on every work/qa/**/manifest.tsv (visual tour, story pass; verdicts in <manifest dir>/verdicts;
     the visual manifest also fails when the tour ran on another build)
  5. text coverage (cover.py report: event lines + choices; bincover.py report: EXE/overlay strings)
  6. width gate (boxes_text.py check)
  7. no unticked line in docs/polish.md; no template placeholder in README.md, which lists every base SHA-1
  8. one xdelta3 patch per .bin the build changed (-B <source size>), re-applied to the clean original and compared
  9. release/Himiko-den_Renge_EN_v<version>.zip (ZIP_STORED): the patches + README.txt. Nothing else (no .cue).

The patched images stay in build/ for testing. A version's files are never overwritten without --force.
Debug tool: tools/debug/warp.py drives the emulator from outside (savestates, Lua pokes); the build itself has no
debug code, and its only debug switches are the INSERT_BINS / INSERT_BIN_IDS bisection variables, refused here.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom"
BUILD = ROOT / "build"
REL = ROOT / "release"
XDELTA = ROOT / "tools/xdelta/xdelta3-3.1.0-x86_64.exe"
PY = [sys.executable, "-X", "utf8"]
TITLE = "Himiko-den: Renge"
SLUG = "Himiko-den_Renge_EN"
PLACEHOLDER = re.compile(r"<(?:Game title|platform|publisher|year|repo|file|size|sha1|game|ext|Dialogue|Menus|Title"
                         r"|Name entry|Songs|Translated|Left in|none known)[^>]*>")


def skill():
    return Path(subprocess.run(PY + [str(ROOT / "tools/skill.py")], capture_output=True, text=True,
                               check=True).stdout.strip())


def step(name, cmd, **kw):
    print(f"== {name}", flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, **kw)
    if r.returncode:
        sys.exit(f"FAILED: {name} (exit {r.returncode})")


def sha1(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def digests(p):
    h, m, c = hashlib.sha1(), hashlib.md5(), 0
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
            m.update(b)
            c = zlib.crc32(b, c)
    return {"size": p.stat().st_size, "crc32": f"{c:08x}", "md5": m.hexdigest(), "sha1": h.hexdigest()}


def originals():
    """[(name, sha1)] from rom.sha1, in its order."""
    out = []
    for ln in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            sha, path = ln.split(None, 1)
            out.append((Path(path.lstrip("*")).name, sha))
    return out


def gates(sk, smoke):
    for var in ("INSERT_BINS", "INSERT_BIN_IDS"):
        if os.environ.get(var):
            sys.exit(f"FAILED: debug tool off: {var} is set (build bisection), unset it")
    step("rom check", PY + [ROOT / "tools/check_rom.py"])
    step("build (normal)", PY + [ROOT / "build.py"])
    step("tests + lint", PY + [ROOT / "tools/check.py"])
    if smoke:
        step("smoke", PY + [sk / "scripts/emu.py", BUILD / "Himiko-den - Renge (Japan) (Disc 1).cue",
                            "--out", ROOT / "work/qa/smoke", "--route", ROOT / "tools/routes/boot.txt", "--smoke"])
    step("leftover Japanese (jpleft)", PY + [ROOT / "tools/jpleft.py"])
    manifests = sorted((ROOT / "work/qa").rglob("manifest.tsv"))
    if not manifests:
        sys.exit("FAILED: no work/qa/**/manifest.tsv")
    for m in manifests:
        step(f"qa_gate {m.relative_to(ROOT)}", PY + [sk / "scripts/qa_gate.py", "check", m, m.parent / "verdicts"])
    step("text coverage (event lines, choices)", PY + [ROOT / "tools/cover.py", "report"])
    step("text coverage (EXE/overlay strings)", PY + [ROOT / "tools/bincover.py", "report"])
    step("width gate", PY + [ROOT / "tools/boxes_text.py", "check"])
    print("== docs/polish.md", flush=True)
    open_ = [ln for ln in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
             if ln.startswith("- [ ]")]
    if open_:
        sys.exit(f"FAILED: docs/polish.md has {len(open_)} unticked lines, first: {open_[0][:120]}")
    print("== README.md", flush=True)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    left = PLACEHOLDER.findall(readme)
    if left:
        sys.exit(f"FAILED: README.md template placeholders: {sorted(set(left))}")
    missing = [n for n, s in originals() if s not in readme]
    if missing:
        sys.exit(f"FAILED: README.md lacks the base SHA-1 of {missing}")


def make_patches(version, force):
    REL.mkdir(exist_ok=True)
    out = []
    for name, want in originals():
        orig, built = ROM / name, BUILD / name
        if sha1(orig) != want:
            sys.exit(f"FAILED: {orig} is not the supported dump")
        if sha1(built) == want:
            print(f"   {name}: unchanged, no patch")
            continue
        patch = REL / f"{Path(name).stem} [EN v{version}].xdelta"
        if patch.exists() and not force:
            sys.exit(f"FAILED: {patch.name} exists (another run of v{version}); pass --force to overwrite")
        print(f"== xdelta {patch.name}", flush=True)
        patch.unlink(missing_ok=True)
        subprocess.run([str(XDELTA), "-e", "-9", "-S", "djw", "-B", str(orig.stat().st_size), "-s", str(orig),
                        str(built), str(patch)], check=True)
        check = REL / "verify.tmp"
        check.unlink(missing_ok=True)
        subprocess.run([str(XDELTA), "-d", "-s", str(orig), str(patch), str(check)], check=True)
        got, exp = sha1(check), sha1(built)
        check.unlink()
        if got != exp:
            sys.exit(f"FAILED: {patch.name} re-applied gives {got}, the build is {exp}")
        print(f"   re-applied to the clean original: {got} = build, {patch.stat().st_size:,} bytes")
        out.append((name, patch, digests(built)))
    return out


README = """{title} - English translation v{version}
{rule}

Unofficial English fan translation of {title} (火魅子伝 恋解; PlayStation, 3 discs; Hakuhodo, 1999).
Patches only: no game data is included. You need your own dump of the Japanese discs. Never share patched images.

Translation status
------------------
Dialogue and story (all event scripts, choices)   translated
Menus, items, battle and map system text           translated
Graphics with text (name plates, cards, banners,
  maps, battle HUD, credits, location cards)       translated (the 火魅子伝 title logo, publisher logos,
                                                   the 天 emblem and the 侍 timer badge stay as art)
Opening disclaimer card (never shown in play)      left in Japanese
Spoken lines in the movies (FMV)                   English subtitles burned into the video
Voice acting, songs, FMV audio                     Japanese audio (unchanged; songs not subtitled)

Base dump (Redump-style names; check before patching)
------------------------------------------------------
{base}

How to patch
------------
Apply each .xdelta to the .bin of the same name with xdelta3 (or a front end such as Delta Patcher):
  xdelta3 -d -s "<original .bin>" "<patch>.xdelta" "<output .bin>"
Give each output the original file name and keep your original .cue files (no .cue changes are needed).
Tracks not listed here are unchanged.

Patched result
--------------
{patched}

Notes
-----
- Tested in PCSX-Redux with the SCPH-5500 BIOS. Start from a cold boot (no savestates from the Japanese game).
- The console's memory card manager shows save titles in Japanese (the BIOS reads Shift-JIS only).
- Memory card saves from the Japanese version load, but their slot titles show the Japanese text the original
  game wrote until you save again.
- Known issues: staff name readings in the credits are best guesses where no published romanisation was found.
  Report anything else on the project's GitHub issues page.
- The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are welcome.
- {title} is (c) Hakuhodo. This project is not affiliated with them.
"""


def table(rows):
    return "\n".join(f"{n}\n  size {d['size']:,}  CRC32 {d['crc32']}  MD5 {d['md5']}\n  SHA-1 {d['sha1']}"
                     for n, d in rows)


def make_zip(version, patches, force):
    z = REL / f"{SLUG}_v{version}.zip"
    if z.exists() and not force:
        sys.exit(f"FAILED: {z.name} exists; pass --force to overwrite")
    base = table([(n, digests(ROM / n)) for n, _ in originals()])
    text = README.format(title=TITLE, version=version, rule="=" * (len(TITLE) + 31 + len(version)), base=base,
                         patched=table([(n, d) for n, _, d in patches]))
    (REL / "README.txt").write_text(text.replace("\n", "\r\n"), encoding="utf-8", newline="")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        for _, p, _ in patches:
            zf.write(p, p.name)
        zf.write(REL / "README.txt", "README.txt")
    with zipfile.ZipFile(z) as zf:
        bad = zf.testzip()
        names = zf.namelist()
    if bad or any(n.endswith((".cue", ".bin")) for n in names):
        sys.exit(f"FAILED: zip check ({bad or names})")
    print(f"== {z.relative_to(ROOT)}: {', '.join(names)} ({z.stat().st_size:,} bytes, SHA-1 {sha1(z)})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default="1.0")
    ap.add_argument("--force", action="store_true", help="overwrite this version's patches and zip")
    ap.add_argument("--skip-smoke", action="store_true", help="iteration only: skip the emulator boot")
    a = ap.parse_args()
    gates(skill(), not a.skip_smoke)
    make_zip(a.version, make_patches(a.version, a.force), a.force)
    print("RELEASE OK (not published: publishing is the owner's call)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
