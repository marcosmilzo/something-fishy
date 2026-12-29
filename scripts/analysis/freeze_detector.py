"""Which numbers does the finished detector use? Writes them, once, to configs/frozen/, which is committed. docs/player-score.md

    uv run python scripts/analysis/freeze_detector.py

1. Copies of the correction layers (models/correction/, data/analysis/chesscom_ordinary_score/layer_*.json) and the Chess.com rating shifts.
2. The 1% line and the rough 0.1% line for every number of games from 10 to 25, both scores, from the 279 honest Lichess players (25 games each):
   each player counts with that many of his own games, drawn at random, kept in order of date; the line is the average over 20 such draws (fishy/eval/real_line.py).
The tests so far used the lines of 10 games from rounds 4 and 5 (line_players_*.parquet): printed next to the new ones, to see that they agree.
"""

import json
import shutil
from pathlib import Path

import numpy as np
import polars as pl
from honest_set_test import IN, larger_set, rounds_complete

from fishy.eval.real_line import tail_line
from fishy.models import verdict as v
from fishy.models.correction import Options

DRAWS, ORDINARY = 20, Path("data/analysis/chesscom_ordinary_score")
SCORES = {"main": "with order", "second": "only critical moves"}


def main():
    v.FROZEN.mkdir(parents=True, exist_ok=True)
    for f in [*Path("models/correction").glob("*.json"), *ORDINARY.glob("layer_*.json")]:
        shutil.copy(f, v.FROZEN / f.name)
    (v.FROZEN / "shifts.json").write_text(json.dumps(json.loads((ORDINARY / "verdict.json").read_text())["shift"], indent=1))
    players, complete = rounds_complete()
    assert complete >= 5
    d = larger_set(players, 5)
    game = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    who = d.group_by("player", "game", maintain_order=True).len()["player"].to_numpy()
    mine = [np.flatnonzero(who == p) for p in players]
    out = {}
    for model in v.MODELS:
        o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        main_, second, _ = v.per_game(o, v.chances(o, model, "lichess"), game)
        out[model] = {}
        for name, per in (("main", main_), ("second", second)):
            rng, out[model][name] = np.random.default_rng(20261229), {}
            for n in range(v.FEWEST, v.MOST + 1):
                made = []
                for _ in range(DRAWS):
                    honest = np.array([v.total(per[:, np.sort(rng.choice(i, min(n, len(i)), replace=False))]) for i in mine])
                    made.append([tail_line(honest, 0.01), tail_line(honest, 0.001)])
                a, b = np.mean(made, 0)
                out[model][name][str(n)] = {"1%": round(float(a), 4), "0.1%": round(float(b), 4)}
            tested = pl.read_parquet(IN / f"line_players_{model}.parquet")[SCORES[name]].to_numpy()
            print(f"{model}, {name} score: 1% line at 10 games {out[model][name]['10']['1%']:.2f} (tested: {tail_line(tested, 0.01):.2f}), at 25 games {out[model][name]['25']['1%']:.2f}")
    (v.FROZEN / "lines.json").write_text(json.dumps(out, indent=1))
    print(f"{len(players)} players, {len(who)} games")


if __name__ == "__main__":
    main()
