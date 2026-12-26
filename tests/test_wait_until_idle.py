"""When may a long search start by itself, and when must it ask?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from wait_until_idle import elsewhere, state, verdict

BASE = {"allowed": True, "untouched": 0.0, "video": False, "claude": False}


def test_starts_only_when_nobody_is_there():
    assert verdict(BASE | {"untouched": 61}, 60, 10, 0) == "FREE"
    assert verdict(BASE | {"untouched": 59}, 60, 10, 0) is None
    assert verdict(BASE | {"untouched": 61, "allowed": False}, 60, 10, 99) is None


def test_a_film_counts_as_use():
    film = BASE | {"untouched": 90, "video": True}
    assert elsewhere(film)
    assert verdict(film, 60, 10, 10) == "IN USE"


def test_working_with_claude_does_not_trigger_a_question():
    assert not elsewhere(BASE | {"claude": True})
    assert elsewhere(BASE)


def test_reads_the_real_mac():
    assert set(state(19)) == set(BASE)
