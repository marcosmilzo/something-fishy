import chess
import pytest

pytest.importorskip("otter_chess")
from fishy.features.otter import WEIGHTS, OtterQuery, load_otter, otter_probabilities

pytestmark = pytest.mark.skipif(not WEIGHTS.exists(), reason="Otter weights missing")


def _query(moves: str, time_control="600+0", clock=300):
    b = chess.Board()
    ucis = [b.push_san(m).uci() for m in moves.split()]
    return OtterQuery(b.fen(), 1500, 1600, time_control, clock, ucis)


@pytest.mark.parametrize("moves", ["e4 e5 Nf3", "e4 e5 Nf3 Nc6 Bc4 Bc5"])  # Black, then White to move
def test_matches_published_api_without_increment(moves):
    model = load_otter("cpu")
    q = _query(moves)
    ours = otter_probabilities(model, [q])[0]
    theirs = model.predict(q.fen, q.elo, q.opponent_elo, q.history, q.time_control, time_remaining=300, top_k=5)
    for m in theirs["moves"]:
        assert ours[m["move"]] == pytest.approx(m["probability"], abs=1e-4)


def test_probabilities_cover_legal_moves_and_use_the_clock():
    model = load_otter("cpu")
    a, b = _query("e4 e5 Qh5 Nc6 Bc4", clock=500), _query("e4 e5 Qh5 Nc6 Bc4", clock=5)
    pa, pb = otter_probabilities(model, [a, b])
    assert set(pa) == {m.uci() for m in chess.Board(a.fen).legal_moves}
    assert sum(pa.values()) == pytest.approx(1, abs=1e-4)
    assert pa != pb
