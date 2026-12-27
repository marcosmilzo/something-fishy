"""Do the habits of playing style mean what docs/playing-style.md says?"""

import chess

from fishy.features.style import HABITS, habits


def names(fen, move):
    b = chess.Board(fen)
    m = b.parse_san(move)
    return {h for h, x in zip(HABITS, habits(b, [m])[0], strict=True) if x}


def test_trades():
    assert {"trades", "queen trades", "queen moves"} <= names("3qk3/8/8/8/8/8/8/3QK3 w - - 0 1", "Qxd8+")
    free = names("3q3k/8/8/8/8/8/8/3QK3 w - - 0 1", "Qxd8+")  # nobody can take back: not a trade
    assert "trades" not in free and "other captures" in free


def test_pawns():
    assert names("6k1/8/8/8/8/8/P5P1/6K1 w - - 0 1", "g4") == {"pawns at the king"}
    assert names("6k1/8/8/8/8/8/P5P1/6K1 w - - 0 1", "a4") == {"pawn moves"}


def test_direction_and_colour():
    assert "retreats" in names("6k1/8/8/3N4/8/8/8/6K1 w - - 0 1", "Nc3")
    assert "retreats" in names("6k1/8/8/3n4/8/8/8/6K1 b - - 0 1", "Nc7")
    assert "enters their half" in names("6k1/8/8/8/8/2n5/8/6K1 b - - 0 1", "Ne2+")


def test_offers_material():
    assert "offers material" in names("6k1/5ppp/8/8/8/3B4/8/6K1 w - - 0 1", "Bxh7+")  # the king can take the bishop for a pawn
    assert "offers material" not in names("6k1/5ppp/8/8/8/3B4/8/6K1 w - - 0 1", "Be4")


def test_attacked_piece_steps_away():
    assert "moves an attacked piece" in names("6k1/8/8/2p5/3N4/8/8/6K1 w - - 0 1", "Nf3")
