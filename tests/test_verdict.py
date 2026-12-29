import numpy as np
import pytest

from fishy.models import verdict as v

FIVE = ["300"] * 12


@pytest.mark.parametrize(("site", "title", "rating", "controls", "path"), [
    ("lichess", "", 1500, FIVE, "lichess"),
    ("lichess", "", 2800, FIVE, "lichess"),
    ("lichess", "", 700, FIVE, ""),
    ("lichess", "BOT", 2000, FIVE, ""),
    ("chesscom", "", 399, FIVE, ""),
    ("chesscom", "", 400, FIVE, "ordinary"),
    ("chesscom", "GM", 2000, FIVE, "ordinary"),
    ("chesscom", "", 2500, FIVE, ""),
    ("chesscom", "GM", 2500, FIVE, "titled"),
    ("chesscom", "GM", 2500, ["180"] * 12, ""),
    ("chesscom", "GM", 3300, FIVE, ""),
])
def test_who_can_be_judged(site, title, rating, controls, path):
    got, group, reason = v.route(site, title, [rating] * len(controls), controls)
    assert got == path
    assert bool(group) == bool(path) != bool(reason)


def test_ten_games_are_needed():
    assert v.route("lichess", "", [1500] * 9, FIVE[:9])[0] == ""
    assert v.route("lichess", "", [1500] * 10, FIVE[:10])[0] == "lichess"


def test_blitz_by_site():
    assert v.is_blitz("180+2", "lichess") and v.is_blitz("300", "chesscom")
    assert v.is_blitz("480", "chesscom") and not v.is_blitz("480", "lichess")
    assert not v.is_blitz("60", "lichess") and not v.is_blitz("600", "chesscom") and not v.is_blitz("1/86400", "chesscom")


def test_count_of_honest_players():
    for score in ("main", "second"):
        for games in (10, 25, 40):
            others = v.honest(score, games)
            assert v.scored_higher(others.max(), score, games) == (0, len(others))
            assert v.scored_higher(others.min() - 1, score, games) == (len(others), len(others))


def test_rank_in_game():
    assert v.rank_in_game(np.array([1.0, 3.0, 2.0, 5.0, 4.0]), np.array([0, 0, 0, 1, 1])).tolist() == [2, 0, 1, 0, 1]
