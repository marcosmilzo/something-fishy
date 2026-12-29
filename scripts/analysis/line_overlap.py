"""Are the honest players above the 1% line the same ones for Allie and Maia-3? docs/player-score.md

    uv run python scripts/analysis/line_overlap.py | tee data/analysis/titled_tuesday_score/overlap.txt

Main score, 10 games per player: 240 titled players (titled_tuesday_score.py) and 279 Lichess players (honest_line.py). Reads saved scores only, prints no names.
Also, with the unchanged Lichess line: 78 and 259 ordinary Chess.com players (chesscom_ordinary_score.py, chesscom_middle_alarms.py) and the 200 accounts marked by Lichess (marked_accounts_score.py), where places are left out.
The titled players' own line is made again with the same random split; the counts must be the known 3 (Allie) and 4 (Maia-3).
"""

from pathlib import Path

import numpy as np
import polars as pl

from fishy.eval.real_line import lines_for_others, tail_line

TITLED, LICHESS, MODELS = Path("data/analysis/titled_tuesday_score"), Path("data/analysis/honest_set"), ("allie", "maia3")


def show(name: str, a: np.ndarray, b: np.ndarray, above_a: np.ndarray, above_b: np.ndarray) -> None:
    n, rank = len(a), [pl.Series(-x).rank("min").to_numpy() for x in (a, b)]
    print(f"\n## {name}: {n} players\nabove the line: Allie {above_a.sum()}, Maia-3 {above_b.sum()}, both {(above_a & above_b).sum()}, at least one {(above_a | above_b).sum()}; both expected by pure chance {above_a.sum() * above_b.sum() / n:.2f}")
    print(f"rank correlation of the two scores over all players: {np.corrcoef(rank[0], rank[1])[0, 1]:+.2f}")
    if len(a) == 200:
        return
    print("each player above a line, place from the top (1 = most suspicious): " + "; ".join(f"Allie {rank[0][i]:.0f}, Maia-3 {rank[1][i]:.0f}" for i in np.flatnonzero(above_a | above_b)))


t = [pl.read_parquet(TITLED / f"players_{m}.parquet") for m in MODELS]
h = [pl.read_parquet(LICHESS / f"line_players_{m}.parquet") for m in MODELS]
main = t[0].columns[2]
print("score:", main, "| Lichess columns:", h[0].columns)
own = []
for d in t:
    fold = np.random.default_rng(1).permutation(len(d)) % 10
    own.append(d.with_columns(own=pl.Series(d[main].to_numpy() > lines_for_others(d[main].to_numpy(), fold)[:, 0]), lichess=pl.Series(d[main].to_numpy() > tail_line(h[len(own)][main].to_numpy(), 0.01))))
assert [int(d["own"].sum()) for d in own] == [3, 4]
j = own[0].join(own[1], on="player", suffix="_m", validate="1:1")
for line in ("own", "lichess"):
    show(f"Titled players, {line} line", j[main].to_numpy(), j[f"{main}_m"].to_numpy(), j[line].to_numpy(), j[f"{line}_m"].to_numpy())
j = h[0].join(h[1], on="player", suffix="_m", validate="1:1")
line = f"real line, {main}"
show("Lichess players, line from real players", j[main].to_numpy(), j[f"{main}_m"].to_numpy(), (j[main] > j[line]).to_numpy(), (j[f"{main}_m"] > j[f"{line}_m"]).to_numpy())
for name, folder in (("Ordinary Chess.com players, Lichess line", "chesscom_ordinary_score"), ("Ordinary Chess.com players 1200 to 2399, Lichess line", "chesscom_ordinary_middle"), ("Accounts marked by Lichess, Lichess line", "marked_score")):
    x, y = (pl.read_parquet(Path("data/analysis") / folder / f"players_{m}.parquet") for m in MODELS)
    j = x.join(y, on="player", suffix="_m", validate="1:1")
    a, b = j[main].to_numpy(), j[f"{main}_m"].to_numpy()
    show(name, a, b, a > tail_line(h[0][main].to_numpy(), 0.01), b > tail_line(h[1][main].to_numpy(), 0.01))
