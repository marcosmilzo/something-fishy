"""Is the pilot of dated games complete and usable? Counts only.

    uv run python scripts/analysis/dated_pilot_look.py | tee data/analysis/dated_pilot_look.txt

Checks per player: 100 different games, 10 a month, all legal and with clocks, rated standard blitz, he is one of the two players. Then: time
controls, on how many days the games were played, rating change, and how many moves of his there are to analyse (from half-move 17, as elsewhere).
"""

import io
import json
from collections import Counter
from pathlib import Path

import chess.pgn
import polars as pl

rows, D = [], Path("data/raw/dated_pilot")
tried = json.loads((D / "tried.json").read_text())
for f in sorted(D.glob("*.pgn")):
    text = io.StringIO(f.read_text())
    while (g := chess.pgn.read_game(text)) is not None:
        h, nodes = g.headers, list(g.mainline())
        assert not g.errors, (f.name, h["Site"], g.errors)
        assert f.stem.lower() in (h["White"].lower(), h["Black"].lower()), (f.name, h["Site"])
        assert "WhiteRatingDiff" in h and "BlackRatingDiff" in h, (f.name, h["Site"])  # rated; tournament games carry the tournament's name instead of "rated"
        assert h["Variant"] == "Standard"
        white = h["White"].lower() == f.stem.lower()
        rows.append({"player": f.stem, "band": tried[f.stem]["band"], "site": h["Site"], "day": h["UTCDate"], "month": h["UTCDate"][:7], "control": h["TimeControl"], "elo": int(h["WhiteElo" if white else "BlackElo"]),
                     "clocks": all(n.clock() is not None for n in nodes), "moves": sum(n.ply() >= 17 and (n.ply() % 2 == 1) == white for n in nodes), "plies": len(nodes)})
d = pl.DataFrame(rows)
per = d.group_by("player").agg(pl.len().alias("games"), pl.col("site").n_unique().alias("different"), pl.col("month").n_unique().alias("months"), pl.col("day").n_unique().alias("days"), pl.col("elo").max() - pl.col("elo").min(), pl.col("control").n_unique().alias("controls"))
print(f"{per.height} players, {len(d)} games, {d['site'].n_unique()} different; everyone has 100 games: {(per['games'] == 100).all()}, 10 months: {(per['months'] == 10).all()}, 10 a month: {(d.group_by('player', 'month').len()['len'] == 10).all()}")
print("players by band:", dict(Counter(tried[p]["band"] for p in per["player"])), "| asked:", len(tried))
print(f"games with every clock: {d['clocks'].mean():.1%}; under 17 half-moves: {(d['plies'] < 17).sum()}; his moves to analyse: {d['moves'].sum()} ({d['moves'].mean():.1f} per game)")
print("time controls:", d["control"].value_counts(sort=True).head(8).rows())
days = d.group_by("player", "month").agg(pl.col("day").n_unique())["day"]
print(f"days on which a month's 10 games were played: median {days.median():.0f}; all on one day in {(days == 1).mean():.0%} of the months")
print(f"rating range inside the 10 months: median {per['elo'].median():.0f} points, largest {per['elo'].max()}")

# Why is a band empty? Trusted blitz players per band as the download script saw them, before and after leaving out players our models already used.
t = pl.read_parquet("data/tables/trusted_players.parquet").filter("trusted")
used = {p for f in ("blitz", "online") for p in pl.read_parquet(f"data/analysis/detectors/{f}.parquet")["player"].unique()}
for s in sorted(t["set"].unique()):
    x = t.filter(pl.col("set") == s).unique("player")
    print(f"trusted, {s}: {dict(sorted(x['band'].value_counts().rows()))} | not used yet: {dict(sorted(x.filter(~pl.col('player').is_in(list(used)))['band'].value_counts().rows()))}")
