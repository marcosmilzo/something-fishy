import io
import shutil
from pathlib import Path

import chess
import chess.engine
import chess.pgn
import pytest

from fishy.features.engine import analyse_game, open_stockfish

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
