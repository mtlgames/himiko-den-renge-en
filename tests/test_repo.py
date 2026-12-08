"""Repo sanity: rom.sha1 is filled in and the copied codecs import."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def test_rom_sha1_has_no_placeholder():
    text = (ROOT / "rom.sha1").read_text(encoding="utf-8")
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
    assert lines, "rom.sha1 lists no files"
    for line in lines:
        sha, name = line.split(None, 1)
        assert len(sha) == 40 and all(c in "0123456789abcdef" for c in sha), line
        assert name.strip().startswith("rom/"), line


def test_codecs_import():
    import tbl  # noqa: F401
    import romdiff  # noqa: F401
