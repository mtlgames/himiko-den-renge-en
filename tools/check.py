"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

Exit code is pytest's: non-zero blocks the commit. Slow emulator/build tests are marked `slow` and skipped here.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    args = [sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-m", "not slow", str(ROOT / "tests")]
    sys.exit(subprocess.call(args + sys.argv[1:], cwd=ROOT))
