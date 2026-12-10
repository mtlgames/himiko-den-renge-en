import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402

LINE = {"id": "EVENT1/X@00010", "kind": "line", "jp": "九峪様、わたし……{wait}", "spk": "02:FFFF"}


def test_wrap_keeps_32_cells_and_boxes():
    text = batches.to_stored(LINE, "Kutani-sama, I finally did it! I really did it, just like I promised you I "
                                   "would back then.{wait}")
    assert text.endswith("{wait}")
    rows = text.split("{wait}")[0].split("\n")
    assert len(rows) == 3 and all(len(r) <= 32 for r in rows)
    assert batches.problems(LINE, text, []) == []


def test_four_rows_fail_and_extra_wait_passes():
    long = "word " * 26
    assert any("rows" in p for p in batches.problems(LINE, batches.to_stored(LINE, long + "{wait}"), []))
    ok = batches.to_stored(LINE, "Kutani-sama " + "word " * 10 + "{wait}" + "word " * 10 + "{wait}")
    assert batches.problems(LINE, ok, []) == []


def test_wrap_is_balanced_and_stubs_fail():
    stored = batches.to_stored(LINE, "Kutani-sama, are you feeling any better now?{wait}")
    rows = stored.removesuffix("{wait}").split("\n")
    assert len(rows) == 2 and min(len(r) for r in rows) >= 6
    stub = "Did you figure out what they\nsay?{wait}"
    assert any("stub" in p for p in batches.problems(LINE, stub, []))
    assert batches.rewrap_english(stub) == "Did you figure\nout what they say?{wait}"
    assert batches.stub_rows(["Kutani-sama...", "Yes."]) == []  # a forced break is not a stub


def test_rules():
    p = batches.problems
    assert any("end with {wait}" in x for x in p(LINE, "Kutani-sama, I...", []))
    assert any("honorific" in x for x in p(LINE, "Kutani, I...{wait}", []))
    assert any("unencodable" in x for x in p(LINE, "Kutani-sama, I\\...{wait}", []))
    choice = {"id": "EVENT1/X@00020", "kind": "choice", "jp": "はい\nいいえ"}
    assert batches.problems(choice, batches.to_stored(choice, "Yes / No"), []) == []
    assert batches.problems(choice, batches.to_stored(choice, "Yes"), [])


def test_shipped_english_passes_lint():
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/batches.py"), "check"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-3000:]


def test_shipped_english_passes_the_box_gate():
    """The width gate (boxes.py over every text group) runs in the one-command check, so the hook runs it."""
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/boxes_text.py"), "check"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]


def test_string_variables_count_at_their_longest_value():
    castle = batches.var_cells("castle")
    assert castle >= len("Hisakajima")
    assert batches.cells(batches.with_vars("ZMAP@80093864", "%s  Unscouted")) == castle + 11
    assert batches.with_vars("EXE@80010ED0", "%-8s C%02d") == "W" * 8 + " C99"
    entry = {"id": "ZMAP@80091DDC", "jp": "x"}
    bad = batches.width_problems(entry, "I said we should attack %s...")
    assert bad and "longest" in bad[0]
    try:
        batches.with_vars("ZMAP@00000000", "%s")
    except KeyError:
        pass
    else:
        raise AssertionError("a %s with no docs/bin_vars.tsv row must not pass")
