import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from review_dispatch import story_verdict  # noqa: E402


def test_ok_with_issue_word_in_prose_is_ok():
    assert story_verdict("Assessment\n**ok.** The gap is not a translation issue.") == "ok"


def test_backticked_forms():
    assert story_verdict("Assessment\n`ok` - no Critical or Important.") == "ok"
    assert story_verdict("Assessment\n`issue` - the punchline is lost, ok otherwise") == "issue"


def test_unmarked_is_issue():
    assert story_verdict("Assessment\nThe chapter reads fine.") == "issue"
    assert story_verdict("") == "issue"
