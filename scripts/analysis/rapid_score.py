"""Does our player score work in rapid? False alarms on real honest Lichess players, and made-up help noticed. docs/player-score.md

    uv run python scripts/analysis/rapid_score.py choose
    sh scripts/locked_run.sh data/analysis/rapid_score .venv/bin/python scripts/analysis/rapid_score.py allie compute        # and maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/rapid_score.py engine
    uv run python scripts/analysis/rapid_score.py allie test | tee data/analysis/rapid_score/test_allie.txt                  # and maia3

Players: trusted Lichess players from the TEST half of rapid_check.py, 50 wanted per rating group from 800 to 2399 (scripts/download/rapid_honest.py), 10 rapid games
each from September to November 2026, after Allie's last training month. Groups by the average rating in these games; whoever is outside 800 to 2399 by now is left out.
Chances: each model with its rapid correction, as rapid_check.py chose it. Nothing is fitted here.
Computing in 12 parts, each written whole or not at all: after a stop, start the same command again. Computing and test are those of titled_tuesday_score.py.

Reading, fixed before any of these games was computed (2026-12-28), as for titled players. Allie and Maia-3 must agree, else "not settled":
  1. FALSE ALARMS, own 1% line (from these players, each judged with a line made without him): all together HOLDS if the lower end of the 95% range is at most 1%,
     SHOWN if the upper end is also at most 5%. Each group alone: its lower end must be at most 1%, else nobody is judged there with this line.
  2. LICHESS LINE, the unchanged one from blitz: the same rule. IF it holds overall and in every group -> proposed to the owner as the one line for blitz and rapid.
     ELSE rapid needs its own line.
  3. HELP NOTICED: average of the ten cases, against the Lichess blitz result below 2400. WORKS AS IN BLITZ if it is not more than 10 points lower.
  4. Do the models fit on these new games too? Shown for every group, it decides nothing: they passed on these players before, with other games. If "find" lies wholly
     above 1.00 somewhere (the dangerous direction), the write-up says so next to the false alarms.
Players found, before any computing: 169, by group 15, 44, 68, 42. Few trusted players below 1200 still play rapid, so a pass there says little.
Limits: trusted is not proven honest; made-up help from our own engine; active players; small groups; nothing is said from 2400 up.
"""

import json
import random
import re
import sys
from io import StringIO
from pathlib import Path

import chess.pgn
import numpy as np
import polars as pl
import titled_tuesday_check as check
import titled_tuesday_score as score

SRC, OUT, GAMES = Path("data/raw/rapid_honest"), Path("data/analysis/rapid_score"), 10
EDGES = (800, 1200, 1600, 2000, 2400)
GROUPS = [f"{lo} to {hi - 1}" for lo, hi in zip(EDGES, EDGES[1:], strict=False)]


def read_games(name: str) -> list[dict]:
    out = []
    for text in ("\n" + (SRC / f"{name}.pgn").read_text()).split("\n[Event ")[1:]:
        g = chess.pgn.read_game(StringIO("[Event " + text))
        h, nodes = g.headers, list(g.mainline())
        clocks = [n.clock() for n in nodes]
        assert name.lower() in (h["White"].lower(), h["Black"].lower())
        if len(nodes) >= 40 and None not in clocks and "FEN" not in h:
            out.append({"game": h["Site"].rsplit("/", 1)[1], "player": name, "date": h["UTCDate"], "time": h["UTCTime"], "tc": h["TimeControl"], "elo": (int(h["WhiteElo"]), int(h["BlackElo"])),
                        "side": int(h["White"].lower() != name.lower()), "moves": [n.move.uci() for n in nodes], "clocks": clocks})
    return out


def choose() -> None:
    rng, out, used, short, outside = random.Random(20261231), [], set(), 0, 0
    for name in sorted(p.stem for p in SRC.glob("*.pgn")):
        mine = [g for g in read_games(name) if g["game"] not in used and len(score.positions([g]))]
        if len(mine) < GAMES:
            short += 1
            continue
        mine = rng.sample(mine, GAMES)
        group = int(np.searchsorted(EDGES, np.mean([g["elo"][g["side"]] for g in mine]), side="right")) - 1
        if not 0 <= group < len(GROUPS):
            outside += 1
            continue
        used |= {g["game"] for g in mine}
        out += [g | {"group": group} for g in mine]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "games.json").write_text(json.dumps(out))
    print(f"{len(out)} games; players per group: {dict(zip(GROUPS, (np.bincount([g['group'] for g in out], minlength=4) // GAMES).tolist(), strict=True))}; left out: {short} too few games, {outside} outside the ratings")


def chances(o, model):
    from fishy.models.correction import Correction

    return Correction.load(score.SAVE / f"rapid_{model}.json").chances(o)


def fit_table(folder: Path, model: str) -> None:
    """Real / expected on these games, each group alone."""
    from correction_blitz import HARD, cell, ratio

    from fishy.models.correction import Options

    d = score.load_all(folder)
    o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
    chance, level = chances(o, model), {g["player"]: g["group"] for g in json.loads((folder / "games.json").read_text())}
    stakes, group = o.stakes(chance), np.array([level[p] for p in d["player"]])
    print("\n## Do the models fit on these games? Real / expected, 1.00 = right\n| Rating | Players | Find | Lose |\n|---|---:|---:|---:|")
    for i, name in enumerate(GROUPS):
        g = group == i
        if g.any():
            who = np.zeros(len(d), int)
            people, who[g] = np.unique(d["player"].to_numpy()[g], return_inverse=True)
            draws, h = np.random.default_rng(0).multinomial(len(people), np.ones(len(people)) / len(people), 2000).astype(float), g & (stakes >= HARD)
            print(f"| {name} | {len(people)} | {cell(ratio(o.first[o.played][g], o.add(chance * o.first)[g], who[g], draws))} | {cell(ratio(o.cost[o.played][h], stakes[h], who[h], draws))} |")


def test(folder: Path, model: str) -> None:
    score.test(folder, GROUPS, chances, "honest Lichess players in rapid", False)
    fit_table(folder, model)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "choose":
        choose()
    elif what == "engine":
        for gs, path in score.parts(OUT, "engine"):
            check.engine(gs, path)
            sys.stdout.flush()
    elif sys.argv[2] == "compute":
        score.human(what, OUT)
    else:
        test(OUT, re.sub(r"\W", "", what))
