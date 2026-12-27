"""What would Allie and Maia-3 expect if the player were stronger than his account? Needed to judge him at the level he shows (shown_level.py).

    sh scripts/locked_run.sh data/analysis/shown_level .venv/bin/python scripts/analysis/shown_level_models.py MODEL SET RAISE [--parts N]

MODEL allie or maia3; RAISE rating points added to the player only, his opponent keeps the rating shown; never above 2900.
SET  honest      blitz and strong sets at their true ratings (accounts below 2400 only)
     understated the same games from 1200 up, both ratings first lowered by 400 (understated_rating.py)
     pilot       the 28 pilot players, their last 50 games
Always inside locked_run.sh (docs/security.md): it runs the models' own code. No internet.
All of them: sh scripts/analysis/shown_level_run.sh
Saved in parts in data/analysis/shown_level/MODEL_SET_RAISE/, so an interrupted run continues.
"""

import json
import re
import sys
import time
from io import StringIO
from pathlib import Path

import polars as pl

model, name, up, begin = sys.argv[1], sys.argv[2], int(sys.argv[3]), time.time()
limit = int(sys.argv[sys.argv.index("--parts") + 1]) if "--parts" in sys.argv else None
D, KEYS, TOP = Path("data/analysis/detectors"), ["game", "player", "ply"], 2900
LOWER = 400 if name == "understated" else 0
OUT = Path(f"data/analysis/shown_level/{model}_{name}_{up}")
PGN = {"blitz": "data/raw/sample_2025-11_10000_blitz.pgn", "strong": "data/raw/strong_blitz/games.pgn"}


def lichess(which):
    d = pl.read_parquet(D / f"{which}.parquet").with_columns(shown=pl.col("elo") - LOWER)
    return d.filter(pl.col("shown") < 2400, pl.col("shown") >= 800)


def last_games():
    g = pl.read_parquet("data/analysis/dated_pilot/games.parquet").sort("player", "date", "time", "game")
    used = pl.read_parquet("data/analysis/detectors/pilot.parquet").select("game", "player").unique()
    return g.join(used, on=["game", "player"], how="semi", maintain_order="left").group_by("player", maintain_order=True).tail(50)


def positions():
    if name == "pilot":
        return pl.read_parquet("data/analysis/dated_pilot/positions.parquet").join(last_games(), on=["game", "player"], how="semi", maintain_order="left")
    out = []
    for which in PGN:
        d = lichess(which)
        h = pl.read_parquet(D / f"human/{which}_positions.parquet").select("game", "ply", "fen", "history").unique(["game", "ply"])
        n = len(d)
        d = d.join(h, on=["game", "ply"], how="inner", suffix="_same")
        assert len(d) == n and (d["fen"] == d["fen_same"]).all()
        out.append(d.with_columns(pl.col("elo", "opp_elo") - LOWER).select(*KEYS, "fen", "played", "elo", "opp_elo", "history"))
    return pl.concat(out)


def games():
    if name == "pilot":
        return [{**g, "elo": (g["white_elo"], g["black_elo"])} for g in last_games().to_dicts()]
    import chess.pgn

    out = []
    for which, path in PGN.items():
        chosen, found = set(lichess(which).select("game", "player").iter_rows()), 0
        for text in ("\n" + Path(path).read_text()).split("\n[Event ")[1:]:
            tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.MULTILINE))
            for side, colour in enumerate(("White", "Black")):
                if (tag["Site"], tag[colour]) in chosen:
                    nodes = list(chess.pgn.read_game(StringIO("[Event " + text.strip())).mainline())
                    out.append({"game": tag["Site"], "player": tag[colour], "moves": [n.move.uci() for n in nodes], "clocks": [n.clock() for n in nodes],
                                "tc": tag["TimeControl"], "elo": (int(tag["WhiteElo"]) - LOWER, int(tag["BlackElo"]) - LOWER), "side": side})
                    found += 1
        assert found == len(chosen)
    return out


if model == "allie":
    from allie_predict import WEIGHTS, read, reference

    rows, size, net = games(), 50, reference.Engine(WEIGHTS, device="cpu").ref  # twice as fast as the graphics chip for single games, same answers within 0.003 (allie_speed.py)

    def answer(part):
        out = []
        for g in part:
            elo = list(g["elo"])
            elo[g["side"]] = min(elo[g["side"]] + up, TOP)
            out += read(net, {**g, "elo": tuple(elo)})
        return pl.DataFrame(out).select(*KEYS, "played", "allie")
else:
    from maia3_predict import predict

    rows, size = positions().to_dicts(), 2500

    def answer(part):
        chance = predict([{**r, "elo": min(r["elo"] + up, TOP)} for r in part], "mps")
        return pl.DataFrame([{**{k: r[k] for k in (*KEYS, "played")}, "maia3": json.dumps(p)} for r, p in zip(part, chance, strict=True)])

OUT.mkdir(parents=True, exist_ok=True)
firsts = range(0, len(rows), size)
for k, first in list(enumerate(firsts))[:limit]:
    path = OUT / f"part_{k:03d}.parquet"
    if not path.exists():
        unfinished = path.with_suffix(".unfinished")
        answer(rows[first : first + size]).write_parquet(unfinished)
        unfinished.rename(path)
        print(f"{model} {name} +{up}: part {k + 1} of {len(firsts)}, {time.time() - begin:.0f} s", flush=True)
if len(list(OUT.glob("part_*.parquet"))) == len(firsts):
    (OUT / "COMPLETE").touch()
    print(f"COMPLETE {model} {name} +{up}")
