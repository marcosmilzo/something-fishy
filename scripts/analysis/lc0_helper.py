"""Do we still notice help when it comes from lc0, a different kind of engine, and not from the engine our detector uses? docs/player-score.md

    sh scripts/locked_run.sh data/analysis/lc0_helper .venv/bin/python scripts/analysis/lc0_helper.py speed        # a short trial: seconds per position
    ... lc0_helper.py speed cpu | speed large        # the same on the processor | on the graphics chip with lc0's own large batches
    sh scripts/locked_run.sh data/analysis/lc0_helper .venv/bin/python scripts/analysis/lc0_helper.py moves        # lc0's best moves; run again to continue
    uv run python scripts/analysis/lc0_helper.py allie test | tee data/analysis/lc0_helper/test_allie.txt          # and maia3

Why: until now the made-up cheater used Stockfish, like our detector, which makes him too easy to notice. lc0 is a neural network with its own taste.
Players: 120 at random of the 279 honest Lichess players, the 10 games each of honest_line.py, help in the last 5. The same games, players, moments (ten cases)
and way to choose among near-equal moves for both helpers; only the engine differs. Near-equal: at most 3 points of expected score below the engine's best, by its
own view. lc0 0.32.1 with the network Homebrew installs with it, 5 lines, 400 nodes for each position (a neural engine is far stronger than any human with that).
Line: each player's own 1% line from honest_line.py (made without him).

Reading, fixed before lc0 was run (2026-12-28). Main score, average over the ten cases; Allie and Maia-3 must agree, else "not settled":
  ROBUST if lc0's help is noticed at most 10 points less than Stockfish's. Otherwise our earlier detection rates are too optimistic by that much, and the write-up says so.
  Shown next to it: how often lc0's first choice is Stockfish's first, and is outside Stockfish's five.
Speed: the first trial took 10 s per position (2026-12-28, Allie on the same chip). lc0 rebuilt its graphics program about 300 times, for each new number of positions
handed over together, and the lock keeps it from saving that program. Batches of at most 8 (used now):
1.3 to 1.6 s after the start. On the processor: 8 to 10 s. All three measured with the other jobs running next to it.
Limits: made-up help; cheaters may use other engines or a phone app with less time; the detector's own engine stays Stockfish.
"""

import sys
import time
from pathlib import Path

import chess
import chess.engine
import numpy as np
import polars as pl

OUT, PEOPLE, NODES, LINES, NEAR = Path("data/analysis/lc0_helper"), 120, 400, 5, 3
PROGRAM, NET = "/opt/homebrew/Cellar/lc0/0.32.1/libexec/lc0", "/opt/homebrew/Cellar/lc0/0.32.1/libexec/42850.pb.gz"
KEYS = ["game", "player", "ply"]
WAYS = {"batch": {"MinibatchSize": 8, "MaxPrefetch": 0}, "cpu": {"Backend": "blas"}, "large": {}}


def chosen() -> list[str]:
    names = pl.read_parquet("data/analysis/honest_set/line_players_allie.parquet")["player"].to_list()
    return sorted(np.random.default_rng(20261228).choice(names, PEOPLE, replace=False).tolist())


def last_half(name: str) -> pl.DataFrame:
    """The open positions of the player's last 5 of the 10 games."""
    d = pl.concat([pl.read_parquet(f"data/analysis/honest_set/engine/r{r}_{name}.parquet") for r in (3, 4)]).filter(pl.col("values").list.first().abs() <= 600).sort("date", "time", "game", "ply")
    games = d["game"].unique(maintain_order=True).to_list()
    return d.filter(pl.col("game").is_in(games[len(games) // 2 :]))


def search(engine, d: pl.DataFrame) -> pl.DataFrame:
    moves, points = [], []
    for fen in d["fen"]:
        lines = engine.analyse(chess.Board(fen), chess.engine.Limit(nodes=NODES), multipv=LINES, game=object())
        moves.append([i["pv"][0].uci() for i in lines])
        points.append([100 * i["wdl"].relative.expectation() for i in lines])
    return d.select(KEYS).with_columns(lc0=pl.Series(moves, dtype=pl.List(pl.String)), points=pl.Series(points, dtype=pl.List(pl.Float64)))


def moves(trial: bool, way: str = "batch") -> None:
    start, done = time.time(), 0
    (OUT / "moves").mkdir(parents=True, exist_ok=True)
    engine = chess.engine.SimpleEngine.popen_uci([PROGRAM, f"--weights={NET}"], timeout=120)
    engine.configure({"UCI_ShowWDL": True, "SmartPruningFactor": 0} | WAYS[way])
    for name in chosen()[: 1 if trial else None]:
        path = OUT / "moves" / f"{name}.parquet"
        if path.exists() and not trial:
            continue
        d = last_half(name)
        if trial:
            d = d.head(60)
            for k in range(0, 60, 10):  # in blocks, so that the start-up does not hide the real speed
                t = time.time()
                search(engine, d[k : k + 10])
                each = (time.time() - t) / 10
                print(f"positions {k + 1} to {k + 10}: {each:.2f} s each", flush=True)
            break
        out = search(engine, d)
        done += len(d)
        out.write_parquet(path.with_suffix(".unfinished"))
        path.with_suffix(".unfinished").rename(path)
        print(f"{done} positions, {time.time() - start:.0f} s", flush=True)
    engine.quit()
    if trial:
        total = sum(len(last_half(n)) for n in chosen())
        print(f"last block {each:.2f} s per position; {total} positions in all: about {each * total / 3600:.1f} hours")
    else:
        print("END")


def test() -> None:
    import player_score_few_moves as few
    from honest_line import IN
    from honest_set_test import CASES, DRAWS, MODEL, SCORES, larger_set
    from player_score_few_moves import OTHER
    from selective_cheater import FINDABLE

    from fishy.models.correction import Options, blitz_chances
    from fishy.models.human_evidence import evidence_of_all
    from fishy.models.player_score import account_score

    names, rng, main = chosen(), np.random.default_rng(1), SCORES[0]
    d = larger_set(names, (3, 4)).join(pl.concat([pl.read_parquet(OUT / "moves" / f"{n}.parquet") for n in names]), on=KEYS, how="left", maintain_order="left")
    sets = {"Stockfish": few.Set(d), "lc0": few.Set(d)}
    s = sets["lc0"]
    lists, points = d["lc0"].to_list(), d["points"].to_list()
    there = np.array([x is not None for x in lists])

    def of(model, what):
        """The detector's evidence, or the model's chance, for lc0's five moves."""
        o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        chance = blitz_chances(o, model)
        x, out, ends = evidence_of_all(o, chance) if what == "evidence" else chance, np.full((len(d), LINES), np.nan), np.r_[o.start[1:], len(o.moves)]
        for i, best in enumerate(lists):
            if best is not None:
                at = {m: k for k, m in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
                out[i, : len(best)] = [x[at[m]] for m in best]
        return out

    s.table[:, 1:6], chance = of(MODEL, "evidence"), np.nan_to_num(of(OTHER, "chance"))
    v = np.array([(list(p) if p is not None else []) + [np.nan] * (LINES - (len(p) if p is not None else 0)) for p in points], float)
    near = np.where(np.isnan(v), 99, np.nanmax(np.where(np.isnan(v), -1, v), 1, keepdims=True) - v) <= NEAR
    for helper in ("careful", "person"):
        allowed = near & (chance >= FINDABLE) if helper == "careful" else near
        weight = np.cumsum(np.where(allowed, chance + 1e-9, 0), 1)
        s.can[helper], s.weight[helper] = s.open & allowed.any(1), weight / np.maximum(weight[:, -1:], 1e-12)

    index = [np.flatnonzero(s.who == p) for p in names]
    last = np.concatenate([np.arange(len(i)) >= len(i) // 2 for i in index])
    assert (there == last[s.gid]).all(), "lc0 has not seen exactly the last half of the games"
    lines = pl.read_parquet(IN / f"line_players_{MODEL}.parquet")
    line = np.array([dict(zip(lines["player"], lines[f"real line, {main}"], strict=True))[n] for n in names])
    same = np.mean([a[0] == b[0] for a, b in zip(lists, d["moves"], strict=True) if a is not None])
    outside = np.mean([a[0] not in b.to_list() for a, b in zip(lists, d["moves"], strict=True) if a is not None])
    print(f"# Help from lc0 against help from Stockfish, detector {MODEL}: {len(names)} players, {s.n} games, help in the last half\n")
    print(f"lc0's first choice is Stockfish's first in {same:.0%} of {there.sum()} positions, and outside its five best in {outside:.0%}\n")
    print("Helped players noticed (%), 1% line, main score\n| Help | Stockfish | lc0 | difference |\n|---|---:|---:|---:|")
    own, seen = s.scores(s.table[:, 0])[main], {}
    for c in CASES:
        for engine, x in sets.items():
            seen[c, engine] = np.mean([[100.0 * (account_score(np.where(last, h, own)[:, None, i])[0] > line[k]) for k, i in enumerate(index)] for h in (x.scores(x.helped(*c))[main] for _ in range(DRAWS))], 0)
        a, b = seen[c, "Stockfish"], seen[c, "lc0"]
        print(f"| {c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'} | {a.mean():.0f} | {b.mean():.0f} | {(b - a).mean():+.0f} |")
    change = np.mean([seen[c, "lc0"] - seen[c, "Stockfish"] for c in CASES], 0)
    lo, hi = np.percentile(change[rng.integers(0, len(names), (4000, len(names)))].mean(1), [2.5, 97.5])
    print(f"\n**Reading, {MODEL}:** average difference {change.mean():+.0f} points ({lo:+.0f} to {hi:+.0f}): " + ("robust" if change.mean() >= -10 else "our earlier detection rates are too optimistic"))


if __name__ == "__main__":
    if sys.argv[1] in ("speed", "moves"):
        moves(sys.argv[1] == "speed", (sys.argv[2:] or ["batch"])[0])
    else:
        test()
