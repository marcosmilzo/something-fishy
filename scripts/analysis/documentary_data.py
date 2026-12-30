"""Real moments and scores for the documentary's visuals (docs/post/documentary.md). Only the 32 open ChessFraud players and the frozen honest scores.

    uv run python scripts/analysis/documentary_data.py          # writes data/analysis/documentary_data.json, prints what was chosen

1. crowd: the 279 honest Lichess players' scores over about as many moves as a typical set below (no names), and the open players' honest and helped sets of
   10 to 25 games, exactly as in final_test.py part B.
2. pulse: one helped game, move by move: our evidence (mean of the two models), whether the player really had help on that move, the position, and the two chances
   the evidence compares: for a person of this rating, and for a person with a computer's help.
3. moments: helped moves that hardly anybody finds, and moves everybody finds.
The game and the moments are PICKED because they show the idea clearly. They illustrate, they are not a result. ChessFraud: CC BY 4.0, consenting volunteers.
"""

import json
import sys
from pathlib import Path

import chess
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent))
from judge_player import judge

from fishy.models import verdict as v
from fishy.models.human_evidence import MODEL_WRONG

OPEN, OUT = Path("data/analysis/final_test/open"), Path("data/analysis/documentary_data.json")


def main():
    helped = {(g["game"], g["player"]): g["helped"] for g in json.loads((OPEN / "games.json").read_text())}
    d = pl.read_parquet(OPEN / "engine.parquet")
    for m in v.MODELS:
        d = d.join(pl.read_parquet(OPEN / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    full = pl.read_parquet("data/external/chessfraud/full.parquet", columns=["game_id", "half_move", "position_before", "move_player", "is_cheating_move"])
    truth = {(g, " ".join(f.split()[:4]), m): bool(c) for g, _, f, m, c in full.iter_rows()}
    d = d.filter(pl.col("values").list.first().abs() <= v.OPEN).sort("player", "game", "ply")

    # 1. the sets, drawn as in final_test.report
    people, draw, sets = np.unique(d["player"].to_numpy()), np.random.default_rng(1), {False: [], True: []}
    lengths = []
    enough = {p for (p,), g in d.group_by("player", "game").len().filter(pl.col("len") >= 10).group_by("player")}
    for flag in (False, True):
        for p in [x for x in people if x in enough]:
            names = list(draw.permutation(sorted(g for (g, q), h in helped.items() if q == p and h == flag))[: v.MOST])
            x = d.filter(pl.col("player") == p, pl.col("game").is_in(names))
            if x["game"].n_unique() >= v.FEWEST:
                sets[flag].append(round(judge(x.sort("game", "ply"), "lichess")["main"], 2))
                lengths.append(len(x))
    typical = int(np.median(lengths))
    crowd = np.sort(v.honest("main", typical)).round(2).tolist()
    print(f"honest sets {len(sets[False])}, helped sets {len(sets[True])}, typical length {typical} moves; honest list {crowd[0]} to {crowd[-1]}; honest sets up to {max(sets[False])}; helped {sorted(sets[True])}")

    # 2 and 3. single games
    games, moments = [], []
    for (p, g), x in d.group_by("player", "game", maintain_order=True):
        r = judge(x, "lichess")
        a, b = r["models"]["allie"], r["models"]["maia3"]
        ev, chance = (a["evidence"] + b["evidence"]) / 2, (a["chance"] + b["chance"]) / 2
        real = np.array([truth[g, " ".join(f.split()[:4]), m] for f, m in x.select("fen", "played").iter_rows()])
        if helped[g, p] and 24 <= len(x) <= 40 and 0.3 <= real.mean() <= 0.6:
            order = ev[real].mean() - ev[~real].mean()
            runs = int((np.diff(real.astype(int)) != 0).sum())
            if runs <= 6:
                size = np.array([chess.Board(f).legal_moves.count() for f in x["fen"]])
                honest = [(1 - MODEL_WRONG) * m["chance"] + MODEL_WRONG / size for m in (a, b)]
                computer = sum(h * np.exp(m["evidence"]) for h, m in zip(honest, (a, b), strict=True)) / 2
                games.append((order, {"evidence": ev.round(2).tolist(), "helped": real.tolist(), "score": round(r["main"], 2), "rating": int(x["elo"][0]), "fens": x["fen"].to_list(),
                                      "played": x["played"].to_list(), "person": (100 * chance).round(1).tolist(), "computer": (100 * computer).round(1).tolist()}))
        for i, row in enumerate(x.to_dicts()):
            top, board = row["values"], chess.Board(row["fen"])
            if len(top) < 2 or row["played"] != row["moves"][0] or abs(top[0]) > 350:
                continue
            item = {"fen": row["fen"], "played": row["played"], "san": board.san(chess.Move.from_uci(row["played"])), "human": round(100 * float(chance[i]), 1),
                    "allie": round(100 * float(a["chance"][i]), 1), "maia3": round(100 * float(b["chance"][i]), 1), "rating": int(row["elo"]), "best": top[0], "second": top[1],
                    "evidence": round(float(ev[i]), 2), "helped": bool(real[i]),
                    "people": sorted(((board.san(chess.Move.from_uci(k)), round(100 * p, 1)) for k, p in json.loads(row["allie"]).items()), key=lambda z: -z[1])[:5]}
            if real[i] and max(item["allie"], item["maia3"]) <= 6 and top[0] - top[1] >= 120:
                moments.append(("rare", item))
            elif not real[i] and min(item["allie"], item["maia3"]) >= 90 and top[0] - top[1] >= 120:
                moments.append(("obvious", item))
    games.sort(key=lambda z: -z[0])
    rare = sorted((m for k, m in moments if k == "rare"), key=lambda m: -m["evidence"])[:12]
    obvious = [m for k, m in moments if k == "obvious"][:200:25]
    for name, some in (("rare", rare), ("obvious", obvious)):
        print(f"\n{name}: {sum(k == name for k, _ in moments)} found")
        for m in some:
            print(m)
    print("\ngames:", len(games), [round(z[0], 2) for z in games[:5]])
    print(games[0][1])
    OUT.write_text(json.dumps({"crowd": crowd, "honest_sets": sets[False], "helped_sets": sets[True], "typical_moves": typical, "pulse": games[0][1], "rare": rare, "obvious": obvious}))


if __name__ == "__main__":
    main()
