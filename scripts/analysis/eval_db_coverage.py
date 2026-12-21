"""How much of a real game is covered by Lichess's precomputed evaluations?

Question: could we skip running Stockfish by using the Lichess evaluation database
(lichess_db_eval.jsonl.zst, ~419M positions)? It is keyed by position (FEN), not by game,
so the answer depends on how often positions from ordinary blitz/rapid games appear in it.

Method: for a random sample of games, query the Lichess cloud-eval API (same evaluations,
one position at a time) for every position and report the hit rate by move number.
Requests are sequential with a delay (Lichess: "Only make one request at a time"); on
HTTP 429 the script stops.

    uv run python scripts/analysis/eval_db_coverage.py --games 12
"""

import argparse
import collections
import random
import time
from pathlib import Path

import chess.pgn
import httpx

CLOUD_EVAL = "https://lichess.org/api/cloud-eval"
BUCKETS = ["1-10", "11-20", "21-30", "31-40", "41-50", "51-60", "61+"]


def load_games(path: Path) -> list[chess.pgn.Game]:
    games = []
    with open(path) as fh:
        while (g := chess.pgn.read_game(fh)) is not None:
            games.append(g)
    return games


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pgn", type=Path, default=Path("data/raw/sample_2024-01_2000.pgn"))
    ap.add_argument("--games", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--delay", type=float, default=0.25, help="seconds between requests")
    ap.add_argument("--deep", type=int, default=20, help="depth counted as 'deep enough'")
    args = ap.parse_args()

    random.seed(args.seed)
    sample = random.sample(load_games(args.pgn), args.games)

    hits, total, deep = collections.Counter(), collections.Counter(), collections.Counter()
    client = httpx.Client(timeout=20, headers={"Accept": "application/json"})
    stopped = False
    for game in sample:
        board = game.board()
        for ply, move in enumerate(game.mainline_moves(), start=1):
            board.push(move)
            bucket = min((ply - 1) // 10, len(BUCKETS) - 1)
            r = client.get(CLOUD_EVAL, params={"fen": board.fen(), "multiPv": 1})
            if r.status_code == 429:
                print("HTTP 429 (rate limited): stopping; wait at least a minute before retrying")
                stopped = True
                break
            total[bucket] += 1
            if r.status_code == 200:
                hits[bucket] += 1
                if r.json().get("depth", 0) >= args.deep:
                    deep[bucket] += 1
            time.sleep(args.delay)
        if stopped:
            break

    print(f"{'plies':>7} {'positions':>9} {'in DB':>6} {f'depth>={args.deep}':>9}")
    for k in sorted(total):
        print(f"{BUCKETS[k]:>7} {total[k]:>9} {hits[k] / total[k]:>6.0%} {deep[k] / total[k]:>9.0%}")
    t, h = sum(total.values()), sum(hits.values())
    if t:
        print(f"overall: {h}/{t} = {h / t:.1%}")


if __name__ == "__main__":
    main()
