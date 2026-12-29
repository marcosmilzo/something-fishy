import sys
from pathlib import Path

import numpy as np
import pytest

from fishy.models import verdict as v

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from judge_player import in_file, read_games  # noqa: E402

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
        for moves in (50, 200, 5000):
            others = v.honest(score, moves)
            assert len(others) == 279
            assert v.scored_higher(others.max(), score, moves) == (0, len(others))
            assert v.scored_higher(others.min() - 1, score, moves) == (len(others), len(others))


def test_rank_in_game():
    assert v.rank_in_game(np.array([1.0, 3.0, 2.0, 5.0, 4.0]), np.array([0, 0, 0, 1, 1])).tolist() == [2, 0, 1, 0, 1]


def game(rating: str = "1500", title: str = "") -> str:
    moves = " ".join(f"{i}. Nf3 {{[%clk 0:04:00]}} Nf6 {{[%clk 0:04:00]}} {i}... Ng1 {{[%clk 0:04:00]}} Ng8 {{[%clk 0:04:00]}}" for i in range(1, 22, 2))
    tags = {"Event": "Rated blitz game", "Site": "https://lichess.org/abcd1234", "White": "someone", "Black": "other", "WhiteElo": rating, "BlackElo": "1500", "TimeControl": "300+0"}
    if title:
        tags["WhiteTitle"] = title
    return "".join(f'[{k} "{x}"]\n' for k, x in tags.items()) + f"\n{moves} *\n\n"


def test_bad_input_does_not_crash():
    assert len(read_games(game(), "someone", "lichess")) == 1
    assert read_games(game(rating="?"), "someone", "lichess") == []
    assert in_file(game(), "nobody") == (0, False)
    assert in_file(game(title="BOT"), "Someone") == (1, True)
