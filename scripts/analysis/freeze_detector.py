"""Which numbers does the finished detector use? Writes them, once, to configs/frozen/, which is committed. docs/player-score.md

    uv run python scripts/analysis/freeze_detector.py

1. Copies of the correction layers (models/correction/, data/analysis/chesscom_ordinary_score/layer_*.json) and the Chess.com rating shifts.
2. For each of the 279 honest Lichess players and his newest 1, 2, ... 25 games: the number of judged moves and both scores (mean of the two models). The command
   takes, for every honest player, the games that come closest to the judged account's number of moves and counts who scored higher. No line, no curve
   (owner, 2026-12-29; by moves and not by games since the peer review of the same day).
"""

import json
import shutil
from pathlib import Path

import numpy as np
import polars as pl
from honest_set_test import larger_set, rounds_complete

from fishy.models import verdict as v
from fishy.models.correction import Options

ORDINARY = Path("data/analysis/chesscom_ordinary_score")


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
    per = {}
    for model in v.MODELS:
        o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        main_, second, _ = v.per_game(o, v.chances(o, model, "lichess"), game)
        per[model] = {"main": main_, "second": second}
    size, out = np.bincount(game), []
    for i in mine:
        row = {"moves": [], "main": [], "second": []}
        for n in range(1, min(len(i), v.MOST) + 1):
            row["moves"].append(int(size[i[-n:]].sum()))
            for name in ("main", "second"):
                row[name].append(round(float(np.mean([v.total(per[m][name][:, i[-n:]]) for m in v.MODELS])), 4))
        out.append(row)
    (v.FROZEN / "honest.json").write_text(json.dumps(out))
    print(f"{len(players)} players, {len(who)} games")


if __name__ == "__main__":
    main()
