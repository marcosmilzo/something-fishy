"""Composite critical score, part 3 "choosing how to suffer": a small sample. What does the engine work cost, and do the numbers make sense on a board?

    uv run python scripts/analysis/suffer_sample.py prepare
    sh scripts/locked_run.sh data/analysis/suffer .venv/bin/python scripts/analysis/maia3_predict.py data/analysis/suffer/sample_replies.parquet data/analysis/suffer/sample_maia3.parquet
        (its closing summary stops with "played not found", because no move was played here; the answers are saved before that)
    uv run python scripts/analysis/suffer_sample.py engine                    # not next to Allie: both need the processor
        (--tiny after engine or look: tries the script with very small searches; the numbers mean nothing)
    uv run python scripts/analysis/suffer_sample.py | tee data/analysis/suffer/sample.txt

The question of part 3: when worse, which move gives a HUMAN opponent the most ways to go wrong?
Sample: 60 positions of ChessFraud's 32 open players, drawn at random: he is worse but not lost (winning chance 10 to 40 with the best move), move 8 or later,
and at least two moves cost at most 10 points of winning chance. At most 3 per player.
Options: those of the engine's five moves that cost at most 10 points, and the move played if it was among the five.
For every option: Maia-3 says how likely each reply of the opponent is, at the opponent's rating (blitz, no clock); the most likely replies until 95% is
covered, 8 at most, are valued by Stockfish (one thread, all of them in one search, so they are compared evenly).
  engine value      his winning chance if the opponent finds the best of these replies
  practical value   his average winning chance over the likely replies (their chances scaled to sum to 1)
  trap              practical minus engine value: what a human opponent gives away on average
  choice            best practical value among the options minus the average over the options: how much it matters HOW he suffers
Two search sizes are timed (100,000 and 300,000 positions per search) and compared, to know what the full run would cost and if the cheap one is enough.
This is a look, not a test: help or no help is not looked at here, so that the reading of the real test can still be fixed honestly.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess
import chess.engine
import numpy as np
import polars as pl

from fishy.features.engine import open_stockfish
from fishy.models.correction import win

OUT, SIZES, COST, COVER, MOST, WORKERS = Path("data/analysis/suffer"), (100_000, 300_000), 10, 0.95, 8, 4


def prepare():
    OUT.mkdir(exist_ok=True)
    opened = {str(p) for g in json.loads(Path("configs/chessfraud_rotation.json").read_text())["groups"] for p in g}
    d = pl.read_parquet("data/tables/chessfraud_moves.parquet", columns=["game", "player", "ply", "fen", "played", "elo", "opp_elo", "moves", "values", "before"])
    assert set(d["player"]) <= opened, "locked players must stay out"
    h = pl.read_parquet("data/analysis/detectors/human/chessfraud_positions.parquet").select("game", "ply", "history").unique(["game", "ply"])
    d = d.join(h, on=["game", "ply"], how="inner").filter(pl.col("before").is_between(10, 40), pl.col("ply") >= 14, pl.col("moves").list.len() >= 2)
    options = []
    for moves, v, played in d.select("moves", "values", "played").iter_rows():
        w = win(np.array(v, float))
        options.append([m for m, x in zip(moves, w, strict=True) if w.max() - x <= COST or m == played])
    d = d.with_columns(options=pl.Series(options)).filter(pl.col("options").list.len() >= 2).sort("game", "player", "ply")
    print(f"{len(d)} such positions in all, {d['options'].list.len().mean():.1f} options each, {d['player'].n_unique()} players")
    d = d.sample(fraction=1, shuffle=True, seed=0).group_by("player", maintain_order=True).head(3).sample(60, seed=0, shuffle=True).with_row_index("id")
    d.write_parquet(OUT / "sample.parquet")
    rows = []
    for r in d.to_dicts():
        for m in r["options"]:
            b = chess.Board(r["fen"])
            b.push_uci(m)
            if not b.is_game_over():
                rows.append({"id": r["id"], "option": m, "fen": b.fen(), "history": f"{r['history']} {m}".strip(), "elo": r["opp_elo"], "opp_elo": r["elo"]})
    pl.DataFrame(rows).write_parquet(OUT / "sample_replies.parquet")
    print(f"sample: {len(d)} positions, {len(rows)} options to look behind")


def likely(chances: dict) -> dict:
    out, total = {}, 0.0
    for m, p in sorted(chances.items(), key=lambda q: -q[1]):
        if total >= COVER or len(out) == MOST:
            break
        out[m], total = p, total + p
    return out


def engine():
    d = pl.read_parquet(OUT / "sample_replies.parquet")
    d = d.with_columns(pl.read_parquet(OUT / "sample_maia3.parquet")["maia3"])
    jobs = [(fen, list(likely(json.loads(t)))) for fen, t in d.select("fen", "maia3").iter_rows()]
    for size in SIZES:
        begin = time.time()

        def work(part, size=size):
            e, out = open_stockfish(threads=1, hash_mb=64), {}
            for i in part:
                b = chess.Board(jobs[i][0])
                e.configure({"Clear Hash": None})
                found = e.analyse(b, chess.engine.Limit(nodes=size), multipv=len(jobs[i][1]), root_moves=[chess.Move.from_uci(m) for m in jobs[i][1]])
                out[i] = json.dumps({x["pv"][0].uci(): x["score"].pov(not b.turn).score(mate_score=1000) for x in found})
            e.quit()
            return out

        with ThreadPoolExecutor(WORKERS) as pool:
            got = {k: v for part in pool.map(work, [range(w, len(jobs), WORKERS) for w in range(WORKERS)]) for k, v in part.items()}
        took = time.time() - begin
        d = d.with_columns(pl.Series(f"cp_{size}", [got[i] for i in range(len(jobs))]))
        print(f"{size} positions per search: {len(jobs)} searches in {took:.0f} s with {WORKERS} engines, {took * WORKERS / len(jobs):.2f} s each")
    d.write_parquet(OUT / "sample_values.parquet")


def values(maia: str, cp: str) -> tuple[float, float]:
    """Engine value and practical value of an option, in points of winning chance for the player who is worse."""
    p, v = likely(json.loads(maia)), json.loads(cp)
    w = {m: float(win(np.array([float(x)]))[0]) for m, x in v.items()}
    share = np.array([p[m] for m in w])
    return min(w.values()), float(share @ np.array(list(w.values())) / share.sum())


def main():
    d, r = pl.read_parquet(OUT / "sample.parquet"), pl.read_parquet(OUT / "sample_values.parquet")
    for size in SIZES:
        both = [values(a, b) for a, b in r.select("maia3", f"cp_{size}").iter_rows()]
        r = r.with_columns(pl.Series(f"engine_{size}", [x[0] for x in both]), pl.Series(f"practical_{size}", [x[1] for x in both]))
    big = SIZES[-1]
    r = r.with_columns(trap=pl.col(f"practical_{big}") - pl.col(f"engine_{big}"))
    gap = (r[f"practical_{SIZES[0]}"] - r[f"practical_{big}"]).abs()
    print(f"{len(d)} positions, {len(r)} options. Small against big search, practical value: middle difference {gap.median():.1f} points, 1 in 10 above {gap.quantile(0.9):.1f}")
    print(f"trap: middle {r['trap'].median():.1f} points, 1 in 10 above {r['trap'].quantile(0.9):.1f}")
    g = r.group_by("id").agg(choice=pl.col(f"practical_{big}").max() - pl.col(f"practical_{big}").mean(), small=pl.col(f"practical_{SIZES[0]}").max() - pl.col(f"practical_{SIZES[0]}").mean(),
                             trick=pl.col("option").sort_by(f"practical_{big}").last(), solid=pl.col("option").sort_by(f"engine_{big}").last())
    print(f"choice: middle {g['choice'].median():.1f} points, 1 in 10 above {g['choice'].quantile(0.9):.1f}; order of the positions, small against big search: {np.corrcoef(g['choice'].rank(), g['small'].rank())[0, 1]:.2f}")
    print(f"the trickiest move is not the engine's best in {(g['trick'] != g['solid']).mean():.0%} of the positions")
    r.write_parquet(OUT / "sample_scored.parquet")
    print("\nPositions where the choice matters most, and least (for the boards)")
    order = g.join(d, on="id").sort("choice", descending=True)
    for x in [*order.head(8).to_dicts(), *order.tail(2).to_dicts()]:
        print(f"\nid {x['id']}  {x['fen']}  rating {x['elo']}, opponent {x['opp_elo']}  choice {x['choice']:.1f}  played {x['played']}")
        for o in r.filter(pl.col("id") == x["id"]).sort(f"practical_{big}", descending=True).to_dicts():
            v, p = json.loads(o[f"cp_{big}"]), likely(json.loads(o["maia3"]))
            replies = ", ".join(f"{m} {p[m]:.0%} -> {float(win(np.array([float(v[m])]))[0]):.0f}" for m in list(p)[:5])
            print(f"  {o['option']}: engine {o[f'engine_{big}']:.0f}, practical {o[f'practical_{big}']:.0f} | {replies}")


if __name__ == "__main__":
    if "--tiny" in sys.argv:
        SIZES = (1_000, 2_000)
    {"prepare": prepare, "engine": engine}.get(sys.argv[1] if len(sys.argv) > 1 else "", main)()
