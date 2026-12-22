import io
import shutil
from pathlib import Path

import chess
import chess.engine
import chess.pgn
import pytest

from fishy.features.engine import analyse_game, open_stockfish
from fishy.features.human import move_probabilities, nearest_maia, open_maia

MAIA = Path(__file__).parents[1] / "models" / "maia" / "maia-1500.pb.gz"


@pytest.mark.skipif(shutil.which("stockfish") is None, reason="stockfish not installed")
def test_stockfish_finds_blunder():
    # Fool's mate: White's 2. g4?? allows 2...Qh4#.
    game = chess.pgn.read_game(io.StringIO("1. f3 e5 2. g4 Qh4# 0-1"))
    with open_stockfish() as eng:
        feats = analyse_game(game, eng, depth=10)
    by_move = {f.move: f for f in feats}
    assert by_move["g2g4"].cp_loss > 500  # allows mate
    assert by_move["d8h4"].top1_match


@pytest.mark.skipif(shutil.which("lc0") is None or not MAIA.exists(), reason="lc0/maia missing")
def test_maia_plays_a_legal_move():
    eng = chess.engine.SimpleEngine.popen_uci([shutil.which("lc0"), f"--weights={MAIA}"])
    try:
        board = chess.Board()
        res = eng.play(board, chess.engine.Limit(nodes=1))
        assert res.move in board.legal_moves
    finally:
        eng.quit()


@pytest.mark.skipif(shutil.which("lc0") is None or not MAIA.exists(), reason="lc0/maia missing")
@pytest.mark.parametrize(
    "fen",
    [
        chess.STARTING_FEN,
        "r3k2r/pppq1ppp/2npbn2/4p3/4P3/2NPBN2/PPPQ1PPP/R3K2R b KQkq - 0 1",  # Black to move, castling both ways
        "8/P6k/8/8/8/8/6K1/8 w - - 0 1",  # promotions
    ],
)
def test_maia_probabilities_cover_every_legal_move(fen):
    board = chess.Board(fen)
    with open_maia(1500) as eng:
        probs = move_probabilities(eng, board)
    assert set(probs) == set(board.legal_moves)
    assert sum(probs.values()) == pytest.approx(1)


def test_nearest_maia_is_clamped():
    assert [nearest_maia(r) for r in (800, 1540, 2600)] == [1100, 1500, 1900]
