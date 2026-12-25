"""Which model predicts human moves best, and does knowing the clock help? Otter, Maia-1, Maia-2, Maia-3 on unseen rapid games.

    P=data/analysis/human_models; S=scripts/analysis
    uv run python $S/human_models_by_clock.py positions data/raw/sample_2025-10_4000_rapid.pgn $P/positions.parquet
    uv run python $S/human_models_by_clock.py otter  $P/positions.parquet $P/otter.parquet
    uv run python $S/human_models_by_clock.py maia1  $P/positions.parquet $P/maia1.parquet
    uv run --script $S/maia2_predict.py              $P/positions.parquet $P/maia2.parquet
    uv run python $S/maia3_predict.py                $P/positions.parquet $P/maia3.parquet     # and maia3_no_history.parquet --no-history
    uv run python $S/human_models_by_clock.py engine $P/positions.parquet $P/engine.parquet
    uv run python $S/human_models_by_clock.py report $P

Blitz: the same in data/analysis/human_models_blitz, from data/raw/sample_2025-11_10000_blitz.pgn with --games 4000,
"otter --main-only" and "blitz" as Maia-2's last argument.

Games are from October 2025 (blitz: November 2025): after the training data of Maia-1 (to 2019), Maia-2 (to 2023) Otter (2024) and Maia-3 (to July 2025).
"""

import argparse
import json
import math
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import chess.engine
import chess.pgn
import numpy as np
import polars as pl

PER_GAME = 5
ENGINE_POSITIONS = 10_000  # the engine is the slow step; positions are grouped by game, so this is ~2,000 games
FLOOR = 1e-4  # Maia-2 rounds to 4 decimals, so floor every model equally


def positions(src: Path, dst: Path, games: int | None = None) -> None:
    rng, rows = random.Random(0), []
    with open(src) as fh:
        n = 0
        while (g := chess.pgn.read_game(fh)) is not None and (games is None or n < games):
            n += 1
            h, b, hist = g.headers, g.board(), []
            base, inc = map(int, h["TimeControl"].split("+"))
            left, spots = {True: float(base), False: float(base)}, []
            for ply, node in enumerate(g.mainline()):
                mover, after = b.turn, node.clock()
                if ply >= 10 and after is not None and b.legal_moves.count() > 1:
                    elo, opp = (int(h[k]) for k in (("WhiteElo", "BlackElo") if mover else ("BlackElo", "WhiteElo")))
                    spots.append({"game": h["Site"], "ply": ply, "fen": b.fen(), "history": " ".join(hist), "elo": elo,
                                  "opp_elo": opp, "tc": h["TimeControl"], "base": base, "before": left[mover], "after": after,
                                  "think": max(0.0, left[mover] + inc - after), "played": node.move.uci()})
                if after is not None:
                    left[mover] = after
                hist.append(node.move.uci())
                b.push(node.move)
            rows += rng.sample(spots, min(PER_GAME, len(spots)))
    dst.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows).write_parquet(dst)
    print(f"{len(rows)} positions from {len({r['game'] for r in rows})} games")


def otter(src: Path, dst: Path, main_only: bool = False) -> None:
    from fishy.features.otter import OtterQuery, load_otter, otter_probabilities

    rows, model = pl.read_parquet(src).to_dicts(), load_otter()

    def run(clock, elo=None, history=True):
        qs = [OtterQuery(r["fen"], elo or r["elo"], elo or r["opp_elo"], r["tc"], clock(r), r["history"].split() if history else [])
              for r in rows]
        return [json.dumps(p) for p in otter_probabilities(model, qs)]

    if main_only:
        pl.DataFrame({"otter": run(lambda r: r["after"])}).write_parquet(dst)
        return
    shuffled = [r["after"] / r["base"] for r in rows]
    random.Random(1).shuffle(shuffled)
    for r, f in zip(rows, shuffled, strict=True):
        r["wrong"] = f * r["base"]
    pl.DataFrame({
        "otter": run(lambda r: r["after"]),
        "otter_clock_before": run(lambda r: r["before"]),
        "otter_wrong_clock": run(lambda r: r["wrong"]),
        "otter_wrong_elo": run(lambda r: r["after"], elo=1500),
        "otter_no_history": run(lambda r: r["after"], history=False),
    }).write_parquet(dst)


def _maia1(args):
    from fishy.features.human import move_probabilities, open_maia

    net, rows = args
    out = []
    with open_maia(net) as eng:
        for i, hist in rows:
            b = chess.Board()
            for m in hist.split():
                b.push_uci(m)
            out.append((i, json.dumps({m.uci(): p for m, p in move_probabilities(eng, b).items()})))
    return out


def maia1(src: Path, dst: Path) -> None:
    from fishy.features.human import nearest_maia

    groups = defaultdict(list)
    for i, r in enumerate(pl.read_parquet(src).iter_rows(named=True)):
        groups[nearest_maia(r["elo"])].append((i, r["history"]))
    with ProcessPoolExecutor(4) as ex:
        res = dict(x for part in ex.map(_maia1, groups.items()) for x in part)
    pl.DataFrame({"maia1": [res[i] for i in range(len(res))]}).write_parquet(dst)


def _engine(rows):
    from fishy.features.engine import MATE_CP, open_stockfish

    def wp(s):
        return 100 / (1 + math.exp(-0.00368208 * s.relative.score(mate_score=MATE_CP)))

    out = []
    with open_stockfish(threads=1, hash_mb=32) as sf:
        for i, fen in rows:
            a = sf.analyse(chess.Board(fen), chess.engine.Limit(nodes=20_000), multipv=2)
            out.append((i, a[0]["pv"][0].uci(), wp(a[0]["score"]), wp(a[1]["score"])))
    return out


def engine(src: Path, dst: Path) -> None:
    todo = list(enumerate(pl.read_parquet(src)["fen"]))[:ENGINE_POSITIONS]
    with ProcessPoolExecutor(8) as ex:
        res = sorted(x for part in ex.map(_engine, [todo[k::8] for k in range(8)]) for x in part)
    pl.DataFrame(res, schema=["i", "best", "wp1", "wp2"], orient="row").write_parquet(dst)


def boot(vals: np.ndarray, games: np.ndarray, n: int = 400) -> tuple[float, float]:
    """95% interval of a mean, resampling whole games."""
    _, g = np.unique(games, return_inverse=True)
    s, c = np.bincount(g, vals), np.bincount(g)
    idx = np.random.default_rng(0).integers(0, len(c), (n, len(c)))
    return tuple(np.percentile(s[idx].sum(1) / c[idx].sum(1), [2.5, 97.5]))


def report(d: Path) -> None:
    df = pl.read_parquet(d / "positions.parquet")
    models = {}
    for f in ("maia1", "maia2", "otter", *(m for m in ("maia3", "maia3_no_history") if (d / f"{m}.parquet").exists())):
        t = pl.read_parquet(d / f"{f}.parquet")
        assert len(t) == len(df)
        models |= {c: [json.loads(x) for x in t[c]] for c in t.columns}
    played, games = df["played"].to_list(), df["game"].to_numpy()
    p = {m: np.array([max(FLOOR, x[mv]) for x, mv in zip(ps, played, strict=True)]) for m, ps in models.items()}
    top = {m: np.array([max(x, key=x.get) == mv for x, mv in zip(ps, played, strict=True)], float) for m, ps in models.items()}
    print(f"{len(df)} positions, {df['game'].n_unique()} games: {d.name}\n")
    print(f"{'model':<20} {'exact move':>10}   {'log loss (lower = better)':<28} difference from Maia-2 (95% interval)   from Otter")
    for m in models:
        diff = -np.log(p[m]) + np.log(p["maia2"])
        lo, hi = boot(diff, games)
        versus = -np.log(p[m]) + np.log(p["otter"])
        lo2, hi2 = boot(versus, games)
        print(f"{m:<20} {top[m].mean():>10.1%}   {-np.log(p[m]).mean():<28.3f} {diff.mean():+.3f} [{lo:+.3f}, {hi:+.3f}]"
              f"                {versus.mean():+.3f} [{lo2:+.3f}, {hi2:+.3f}]")

    frac = df["before"].to_numpy() / df["base"].to_numpy()
    think, elo = df["think"].to_numpy(), df["elo"].to_numpy()

    def table(title, groups, mask, y, probs):
        print(f"\n{title}")
        print(f"{'':<16} {'n':>6} {'really':>8} " + " ".join(f"{m:>8}" for m in probs))
        for name, sel in groups:
            s = sel & mask
            if s.sum() < 40:
                print(f"{name:<16} {s.sum():>6}  too few")
                continue
            lo, hi = boot(y[s], games[s])
            print(f"{name:<16} {s.sum():>6} {y[s].mean():>8.1%} " + " ".join(f"{v[s].mean():>8.1%}" for v in probs.values())
                  + f"   (really: {lo:.0%}-{hi:.0%})")

    clock = [("under 10% left", frac < .1), ("10-30%", (frac >= .1) & (frac < .3)), ("30-60%", (frac >= .3) & (frac < .6)), ("over 60%", frac >= .6)]
    spent = [("under 2 s", think < 2), ("2-5 s", (think >= 2) & (think < 5)), ("5-15 s", (think >= 5) & (think < 15)), ("15-45 s", (think >= 15) & (think < 45)), ("over 45 s", think >= 45)]
    main = [m for m in ("maia1", "maia2", "otter", "maia3") if m in models]
    print("\nlog loss by clock left / rating")
    for name, s in clock + [("rating <1400", elo < 1400), ("1400-1799", (elo >= 1400) & (elo < 1800)), ("1800+", elo >= 1800), ("2000+", elo >= 2000)]:
        print(f"{name:<16} {s.sum():>6} " + " ".join(f"{m} {-np.log(p[m][s]).mean():.3f}" for m in [*main, "otter_wrong_clock"] if m in p))

    if not (d / "engine.parquet").exists():
        return
    e = pl.read_parquet(d / "engine.parquet").sort("i")
    n = len(e)
    best, gap = e["best"].to_list(), (e["wp1"] - e["wp2"]).to_numpy()
    played, games, frac, think = played[:n], games[:n], frac[:n], think[:n]
    clock, spent = ([(k, v[:n]) for k, v in g] for g in (clock, spent))
    y = np.array([a == b for a, b in zip(best, played, strict=True)], float)
    pb = {m: np.array([x[b] for x, b in zip(models[m][:n], best, strict=True)]) for m in main}
    only = gap >= 10
    hard = only & (pb["maia2"] < .3)
    table("ONLY MOVES (best is 10+ WP points ahead): how often found, by clock left", clock, only, y, pb)
    table("HARD ONLY MOVES (and Maia-2 gives it under 30%): by clock left", clock, hard, y, pb)
    table("HARD ONLY MOVES: by think time", spent, hard, y, pb)
    table("HARD ONLY MOVES, 5+ min games with over 30% clock left: by think time", spent, hard & (frac >= .3), y, pb)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("positions", "otter", "maia1", "engine", "report"))
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path, nargs="?")
    ap.add_argument("--games", type=int, help="positions: only the first N games")
    ap.add_argument("--main-only", action="store_true", help="otter: only the normal version")
    a = ap.parse_args()
    if a.step == "report":
        report(a.src)
    elif a.step == "positions":
        positions(a.src, a.dst, a.games)
    elif a.step == "otter":
        otter(a.src, a.dst, a.main_only)
    else:
        globals()[a.step](a.src, a.dst)


if __name__ == "__main__":
    main()
