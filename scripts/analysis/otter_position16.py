"""Position 16 of the chess-pro test (Lichess puzzle 05Jq7): does Otter expect Kh5 more often with more time?

Fetches the original game once (one Lichess API request) because Otter also uses the previous moves.

    uv run python scripts/analysis/otter_position16.py
"""

import json
from pathlib import Path

import chess
import httpx

from fishy.features.human import move_probabilities, open_maia
from fishy.features.otter import OtterQuery, load_otter, otter_probabilities

CACHE = Path("data/analysis/puzzle_05Jq7.json")

if not CACHE.exists():
    r = httpx.get("https://lichess.org/api/puzzle/05Jq7", timeout=30)
    r.raise_for_status()
    CACHE.write_text(r.text)
data = json.loads(CACHE.read_text())
board = chess.Board()
history = [board.push_san(san).uci() for san in data["game"]["pgn"].split()]
key = next(i for i in json.loads(Path("docs/chess-pro-test/key.json").read_text()) if i["id"] == 16)
assert board.board_fen() == chess.Board(key["fen"]).board_fen(), "game does not reach position 16"
print("original game:", data["game"].get("clock"), data["game"].get("perf", {}).get("name"), "| player rating used: 1800\n")

best = chess.Move.from_uci("g4h5")
model = load_otter("cpu")
tests = [("600+0", s) for s in (600, 300, 120, 60, 30, 10, 3)] + [("900+10", s) for s in (900, 300, 60, 10)]
tests += [("180+0", s) for s in (180, 60, 10)] + [("1800+0", s) for s in (1800, 600, 60)]
qs = [OtterQuery(board.fen(), 1800, 1800, tc, s, history) for tc, s in tests]
print(f"{'game':<8} {'time left':>9} {'Kh5':>7} {'Kf4':>7}   top three moves")
for (tc, s), p in zip(tests, otter_probabilities(model, qs), strict=True):
    top = ", ".join(f"{board.san(chess.Move.from_uci(m))} {v:.0%}" for m, v in list(p.items())[:3])
    print(f"{tc:<8} {s:>8}s {p[best.uci()]:>7.1%} {p['g4f4']:>7.1%}   {top}")
print("\nby rating, 600+0 with 300 s left:")
elos = (1100, 1500, 1800, 2000)
for e, p in zip(elos, otter_probabilities(model, [OtterQuery(board.fen(), e, e, "600+0", 300, history) for e in elos]), strict=True):
    print(f"  {e}: Kh5 {p[best.uci()]:.1%}, Kf4 {p['g4f4']:.1%}")
with open_maia(1800) as m:
    mp = move_probabilities(m, board)
print(f"\nMaia-1800 (no clock): Kh5 {mp[best]:.1%}, Kf4 {mp[chess.Move.from_uci('g4f4')]:.1%}")
