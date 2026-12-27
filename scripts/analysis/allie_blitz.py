"""What does Allie expect in the honest blitz games? Needed to fit and test its correction layer (docs/correction-layer.md).

    sh scripts/locked_run.sh data/analysis/allie .venv/bin/python scripts/analysis/allie_blitz.py        # --parts N for a trial
    sh scripts/locked_run.sh data/analysis/allie .venv/bin/python scripts/analysis/allie_blitz.py --set strong      # the players from 2400 up
    ... allie_blitz.py --set strong --lower 400      both players shown to Allie 400 rating points too low (understated_rating.py); from 1200 up only.
                                                     Writes strong_minus400.parquet

Always inside locked_run.sh (docs/security.md). Same games and players as blitz_positions.py, with both players' clocks, read as in allie_predict.py.
The games are from November 2025, a month Allie was trained on; the pilot showed that this makes no difference that matters (dated_pilot_months.py).
Saves 100 games a part in data/analysis/allie/blitz_parts/, continues after an interruption; when complete writes data/analysis/allie/blitz.parquet:
one row per move of the player.
"""

import json
import re
import sys
import time
from io import StringIO
from pathlib import Path

import chess.pgn
import polars as pl
from allie_predict import WEIGHTS, read, reference

OUT, KEYS, SIZE, start = Path("data/analysis/allie"), ["game", "player", "ply"], 100, time.time()
NAME = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "blitz"
PGN = {"blitz": "data/raw/sample_2025-11_10000_blitz.pgn", "strong": "data/raw/strong_blitz/games.pgn"}[NAME]
LOWER = int(sys.argv[sys.argv.index("--lower") + 1]) if "--lower" in sys.argv else 0
SAVE = f"{NAME}_minus{LOWER}" if LOWER else NAME
PARTS = OUT / f"{SAVE}_parts"
PARTS.mkdir(exist_ok=True)
limit = int(sys.argv[sys.argv.index("--parts") + 1]) if "--parts" in sys.argv else None
wanted = pl.read_parquet(f"data/analysis/detectors/{NAME}.parquet")
if LOWER:
    wanted = wanted.filter(pl.col("elo") >= 1200)
chosen = set(wanted.select("game", "player").iter_rows())
games = []
for text in ("\n" + Path(PGN).read_text()).split("\n[Event ")[1:]:
    tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.MULTILINE))
    for side, colour in enumerate(("White", "Black")):
        if (tag["Site"], tag[colour]) in chosen:
            nodes = list(chess.pgn.read_game(StringIO("[Event " + text.strip())).mainline())
            games.append({"game": tag["Site"], "player": tag[colour], "moves": [n.move.uci() for n in nodes], "clocks": [n.clock() for n in nodes],
                              "tc": tag["TimeControl"], "elo": (int(tag["WhiteElo"]) - LOWER, int(tag["BlackElo"]) - LOWER), "side": side})
assert len(games) == len(chosen), (len(games), len(chosen))
known = sum(c is not None for g in games for c in g["clocks"]) / sum(len(g["moves"]) for g in games)
print(f"{len(games)} games, clock known for {known:.1%} of all moves", flush=True)
net, firsts = reference.Engine(WEIGHTS, device="mps").ref, range(0, len(games), SIZE)
for k, first in list(enumerate(firsts))[:limit]:
    path = PARTS / f"part_{k:03d}.parquet"
    if not path.exists():
        pl.DataFrame([r for g in games[first : first + SIZE] for r in read(net, g)]).write_parquet(path)
        print(f"part {k + 1} of {len(firsts)}, {time.time() - start:.0f} s", flush=True)
files = sorted(PARTS.glob("part_*.parquet"))
if len(files) == len(firsts):
    d = pl.concat([pl.read_parquet(f) for f in files])
    assert not d.select(KEYS).is_duplicated().any()
    both = wanted.select(*KEYS, "played").join(d, on=KEYS, how="left")
    assert both["allie"].null_count() == 0 and (both["played"] == both["played_right"]).all(), "moves do not line up with blitz.parquet"
    d.write_parquet(OUT / f"{SAVE}.parquet")
    p = [json.loads(x) for x in both["allie"]]
    print(f"COMPLETE: {len(d)} moves, all {len(wanted)} positions of {NAME}.parquet covered; exact move there {sum(max(q, key=q.get) == m for q, m in zip(p, both['played'], strict=True)) / len(p):.1%}")
