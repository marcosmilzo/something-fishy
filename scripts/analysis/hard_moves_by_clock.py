"""At equal difficulty, do people find hard only moves more often with more time LEFT?

    S=scripts/analysis; G=data/raw/sample_2025-11_20000_rapid.pgn; D=data/analysis/hard_moves/rapid
    uv run python $S/hard_moves_by_clock.py candidates $G $D --per-band 35000
    uv run python $S/hard_moves_by_clock.py engine $D
    uv run python $S/hard_moves_by_clock.py humans $D            # Maia-1 and Otter
    uv run --script $S/maia2_predict.py $D/only.parquet $D/maia2.parquet rapid
    uv run python $S/maia3_predict.py $D/only.parquet $D/maia3.parquet      # optional: only for the last table
    uv run python $S/hard_moves_by_clock.py report $D

Blitz: the same with the blitz games, D=.../blitz, --per-band 20000 and "blitz" for Maia-2.

Only move: the best move is at least 10 win-probability points ahead of the second.
Hard: Maia-1 and Maia-2, neither of which knows the clock, give it under 30% on average.
Clock left is the clock *before* the move, as a share of the base time and in seconds.
"""

import argparse
import json
import math
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from io import StringIO
from pathlib import Path

import chess
import chess.engine
import chess.pgn
import numpy as np
import polars as pl
from human_models_by_clock import boot, maia1

BANDS = ["<10%", "10-30%", "30-60%", ">60%"]
CUTS = [0.1, 0.3, 0.6]
SECONDS = ["<10 s", "10-30 s", "30-60 s", "1-3 min", ">3 min"]
SEC_CUTS = [10, 30, 60, 180]
MIN_PLY = 10
GAP = 10  # win-probability points that make an only move
HARD = 0.30
MODELS = ["maia1", "maia2", "otter"]


# --- candidates -------------------------------------------------------------------------------

def _read(text: str) -> dict | None:
    g = chess.pgn.read_game(StringIO(text))
    nodes = list(g.mainline())
    clocks = [n.clock() for n in nodes]
    if None in clocks:
        return None
    h = g.headers
    base, inc = map(int, h["TimeControl"].split("+"))
    if base < 60:
        return None
    return {"game": h["Site"], "elos": (int(h["WhiteElo"]), int(h["BlackElo"])), "tc": h["TimeControl"], "base": base,
            "inc": inc, "moves": [n.move.uci() for n in nodes], "clocks": clocks}


def _build(job: tuple[dict, list[int]]) -> list[dict]:
    g, plies = job
    b, want, out, was_capture = chess.Board(), set(plies), [], False
    for ply, mv in enumerate(g["moves"]):
        move = chess.Move.from_uci(mv)
        if ply in want and b.legal_moves.count() > 1:
            side, before = ply % 2, g["clocks"][ply - 2]
            last = chess.Move.from_uci(g["moves"][ply - 1])
            out.append({"game": g["game"], "ply": ply, "fen": b.fen(), "history": " ".join(g["moves"][:ply]),
                        "elo": g["elos"][side], "opp_elo": g["elos"][1 - side], "tc": g["tc"], "base": g["base"],
                        "inc": g["inc"], "before": before, "after": g["clocks"][ply],
                        "think": max(0.0, before + g["inc"] - g["clocks"][ply]), "played": mv,
                        "last_capture": chess.square_name(last.to_square) if was_capture else "",
                        "n_legal": b.legal_moves.count(), "pieces": len(b.piece_map()), "check": b.is_check()})
        was_capture = b.is_capture(move)
        b.push(move)
    return out


def candidates(src: Path, d: Path, per_band: int) -> None:
    texts = ["[Event " + t for t in ("\n" + src.read_text()).split("\n[Event ")[1:]]
    with ProcessPoolExecutor(8) as ex:
        games = [g for g in ex.map(_read, texts, chunksize=100) if g]
        spots = [[] for _ in BANDS]
        for i, g in enumerate(games):
            for ply in range(MIN_PLY, len(g["moves"])):
                spots[int(np.digitize(g["clocks"][ply - 2] / g["base"], CUTS))].append((i, ply))
        rng, chosen = random.Random(0), {}
        print(f"{len(games)} games; positions per clock band {[len(s) for s in spots]}")
        for s in spots:
            for i, ply in rng.sample(s, min(per_band, len(s))):
                chosen.setdefault(i, []).append(ply)
        rows = [r for part in ex.map(_build, [(games[i], p) for i, p in chosen.items()], chunksize=50) for r in part]
    weights = [max(1.0, len(s) / per_band) for s in spots]  # undo the oversampling in pooled averages
    df = pl.DataFrame(rows)
    band = np.digitize((df["before"] / df["base"]).to_numpy(), CUTS)
    d.mkdir(parents=True, exist_ok=True)
    df.with_columns(band=pl.Series(band), weight=pl.Series(np.array(weights)[band])).write_parquet(d / "candidates.parquet")
    print(f"{len(df)} candidates from {df['game'].n_unique()} games: {np.bincount(band).tolist()} per band")


# --- engine -----------------------------------------------------------------------------------

def _analyse(job: tuple[list[tuple[int, str]], int]) -> list[tuple]:
    from fishy.features.engine import MATE_CP, open_stockfish

    def wp(s):
        return 100 / (1 + math.exp(-0.00368208 * s.relative.score(mate_score=MATE_CP)))

    rows, nodes = job
    out = []
    with open_stockfish(threads=1, hash_mb=32) as sf:
        for i, fen in rows:
            a = sf.analyse(chess.Board(fen), chess.engine.Limit(nodes=nodes), multipv=2)
            out.append((i, a[0]["pv"][0].uci(), wp(a[0]["score"]), wp(a[0]["score"]) - wp(a[1]["score"])))
    return out


def _pass(df: pl.DataFrame, nodes: int) -> pl.DataFrame:
    todo = list(enumerate(df["fen"]))
    with ProcessPoolExecutor(8) as ex:
        res = sorted(x for part in ex.map(_analyse, [(todo[k::8], nodes) for k in range(8)]) for x in part)
    r = pl.DataFrame(res, schema=["i", "best", "wp", "gap"], orient="row")
    return df.drop([c for c in ("best", "wp", "gap") if c in df.columns]).hstack(r.drop("i"))


def engine(d: Path) -> None:
    df = _pass(pl.read_parquet(d / "candidates.parquet"), 3_000).filter(pl.col("gap") >= GAP - 2)
    print(f"{len(df)} pass the quick screen")
    df = _pass(df, 60_000).filter(pl.col("gap") >= GAP)
    capture = [chess.Board(f).is_capture(chess.Move.from_uci(m)) for f, m in zip(df["fen"], df["best"], strict=True)]
    df = df.with_columns(found=pl.col("best") == pl.col("played"), best_capture=pl.Series(capture),
                         recapture=pl.col("best").str.slice(2, 2) == pl.col("last_capture"))
    df.write_parquet(d / "only.parquet")
    print(f"{len(df)} only moves confirmed: {np.bincount(df['band'], minlength=4).tolist()} per band")


# --- human models -----------------------------------------------------------------------------

def humans(d: Path) -> None:
    from fishy.features.otter import OtterQuery, load_otter, otter_probabilities

    src = d / "only.parquet"
    maia1(src, d / "maia1.parquet")
    rows, net = pl.read_parquet(src).to_dicts(), load_otter()

    def run(clock):
        qs = [OtterQuery(r["fen"], r["elo"], r["opp_elo"], r["tc"], clock(r), r["history"].split()) for r in rows]
        return [json.dumps(p) for p in otter_probabilities(net, qs)]

    pl.DataFrame({
        "otter": run(lambda r: r["before"]),  # what is known before the move
        "otter_after": run(lambda r: r["after"]),  # as trained
        "otter_fixed": run(lambda r: 0.5 * r["base"]),  # clock-free: half the time left for everyone
    }).write_parquet(d / "otter.parquet")


# --- report -----------------------------------------------------------------------------------

def logit(p):
    p = np.clip(p, 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def fit(x: np.ndarray, y: np.ndarray, w: np.ndarray, start=None) -> np.ndarray:
    """Logistic regression by Newton steps; a tiny ridge keeps rare categories stable."""
    beta = np.zeros(x.shape[1]) if start is None else start.copy()
    ridge = np.eye(x.shape[1]) * 1e-2
    for _ in range(25):
        p = 1 / (1 + np.exp(-np.clip(x @ beta, -30, 30)))
        step = np.linalg.solve((x * (w * p * (1 - p))[:, None]).T @ x + ridge, x.T @ (w * (y - p)) - ridge @ beta)
        beta += step
        if np.abs(step).max() < 1e-6:
            break
    return beta


def adjusted(group: np.ndarray, k: int, z: np.ndarray, y: np.ndarray, games: np.ndarray, n_boot: int = 300):
    """Find rate per clock group if every group held the same mix of positions, and differences from the last group."""
    z = (z - z.mean(0)) / np.where(z.std(0) > 0, z.std(0), 1)
    x = np.hstack([np.eye(k)[group], z])
    _, g = np.unique(games, return_inverse=True)
    rng = np.random.default_rng(0)

    def rates(w, start=None):
        beta = fit(x, y, w, start)
        eta = z @ beta[k:]
        r = np.array([np.average(1 / (1 + np.exp(-(beta[j] + eta))), weights=w) for j in range(k)])
        return beta, np.concatenate([r, r - r[-1]])

    beta, point = rates(np.ones(len(y)))
    n = g.max() + 1
    sims = [rates(np.bincount(rng.integers(0, n, n), minlength=n)[g].astype(float), beta)[1] for _ in range(n_boot)]
    lo, hi = np.percentile(sims, [2.5, 97.5], axis=0)
    return point, lo, hi


def wboot(num: np.ndarray, w: np.ndarray, games: np.ndarray, n: int = 400):
    _, g = np.unique(games, return_inverse=True)
    s, c = np.bincount(g, num * w), np.bincount(g, w)
    idx = np.random.default_rng(0).integers(0, len(c), (n, len(c)))
    return np.percentile(s[idx].sum(1) / c[idx].sum(1), [2.5, 97.5])


def report(d: Path) -> None:
    df = pl.read_parquet(d / "only.parquet")
    p = {}
    for f in ("maia1", "maia2", "otter", *(["maia3"] if (d / "maia3.parquet").exists() else [])):
        t = pl.read_parquet(d / f"{f}.parquet")
        assert len(t) == len(df)
        for c in t.columns:
            p[c] = np.array([json.loads(x)[m] for x, m in zip(t[c], df["best"], strict=True)])
    y, games, w = df["found"].to_numpy().astype(float), df["game"].to_numpy(), df["weight"].to_numpy()
    band, elo = df["band"].to_numpy(), df["elo"].to_numpy()
    sec = np.digitize(df["before"].to_numpy(), SEC_CUTS)
    ease = (p["maia1"] + p["maia2"]) / 2
    hard = ease < HARD
    print(f"# {d.name}: {len(df)} only moves, {df['game'].n_unique()} games; {hard.sum()} hard\n")

    base = np.column_stack([logit(p["maia1"]), logit(p["maia2"]), elo, df["opp_elo"], df["gap"], df["wp"], df["ply"],
                            df["n_legal"], df["pieces"], df["check"], df["best_capture"], df["recapture"],
                            df["base"], df["inc"]]).astype(float)

    def clock_table(title, mask, group, names, z):
        used = [j for j in range(len(names)) if (mask & (group == j)).sum() >= 50]
        if len(used) < 2:
            print(f"\n## {title}: too few positions")
            return
        sel = mask & np.isin(group, used)
        remap = np.array([used.index(j) if j in used else 0 for j in range(len(names))])
        pt, lo, hi = adjusted(remap[group[sel]], len(used), z[sel], y[sel], games[sel])
        k = len(used)
        print(f"\n## {title}\n| Clock left | n | games | found (raw) | expected Maia-1 | Maia-2 | Otter | found (adjusted) | difference from most time |")
        print("|---|---:|---:|---|---:|---:|---:|---|---|")
        for j, name in enumerate(names):
            s = mask & (group == j)
            if j not in used:
                print(f"| {name} | {s.sum()} | too few |||||||")
                continue
            i, (a, b) = used.index(j), boot(y[s], games[s])
            diff = "reference" if i == k - 1 else f"{100 * pt[k + i]:+.1f} ({100 * lo[k + i]:+.1f} to {100 * hi[k + i]:+.1f})"
            print(f"| {name} | {s.sum()} | {len(np.unique(games[s]))} | {y[s].mean():.1%} ({a:.0%}-{b:.0%}) | "
                  + " | ".join(f"{p[m][s].mean():.1%}" for m in MODELS)
                  + f" | {pt[i]:.1%} ({lo[i]:.0%}-{hi[i]:.0%}) | {diff} |")

    everyone = np.ones(len(df), bool)
    clock_table("Hard only moves, share of the clock", hard, band, BANDS, base)
    clock_table("Hard only moves, seconds", hard, sec, SECONDS, base)
    clock_table("All only moves, share of the clock", everyone, band, BANDS, base)
    clock_table("All only moves, seconds", everyone, sec, SECONDS, base)
    clock_table("Not hard (models say 30%+), seconds", ~hard, sec, SECONDS, base)
    print("\n# Checks on the hard result")
    with_otter = np.column_stack([base, logit(p["otter_fixed"])])
    clock_table("Difficulty also from Otter with a fixed clock (seconds)", hard, sec, SECONDS, with_otter)
    hard3 = (p["maia1"] + p["maia2"] + p["otter_fixed"]) / 3 < HARD
    clock_table("Hard defined with all three models (seconds)", hard3, sec, SECONDS, with_otter)
    clock_table("Without increment (seconds)", hard & (df["inc"].to_numpy() == 0), sec, SECONDS, base)
    clock_table("Middlegame, 16+ pieces (seconds)", hard & (df["pieces"].to_numpy() >= 16), sec, SECONDS, base)

    print("\n# Do the models underestimate people? All only moves, really found minus expected (points)")
    print("Weighted back to the natural mix of clock levels.\n\n| Group | n | really found | Maia-1 | Maia-2 | Otter (clock before) | Otter (clock after) |" + (" Maia-3 |" if "maia3" in p else ""))
    print("|---|---:|---:|---|---|---|---|" + ("---|" if "maia3" in p else ""))
    groups = [("all", everyone)] + [(f"clock {b}", band == j) for j, b in enumerate(BANDS)] + [
        (f"left {b}", sec == j) for j, b in enumerate(SECONDS)] + [
        ("rated <1200", elo < 1200), ("1200-1499", (elo >= 1200) & (elo < 1500)), ("1500-1799", (elo >= 1500) & (elo < 1800)),
        ("1800-1999", (elo >= 1800) & (elo < 2000)), ("2000+", elo >= 2000)] + [
        (f"models say {int(100 * a)}-{int(100 * b)}%", (ease >= a) & (ease < b))
        for a, b in ((0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01))]
    for name, s in groups:
        cells = []
        for m in [*MODELS, "otter_after", *(["maia3"] if "maia3" in p else [])]:
            e = y[s] - p[m][s]
            lo, hi = wboot(e, w[s], games[s])
            cells.append(f"{100 * np.average(e, weights=w[s]):+.1f} ({100 * lo:+.1f} to {100 * hi:+.1f})")
        print(f"| {name} | {s.sum()} | {np.average(y[s], weights=w[s]):.1%} | " + " | ".join(cells) + " |")
    print("\nTime controls:", Counter(df["tc"]).most_common(6))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("candidates", "engine", "humans", "report"))
    ap.add_argument("paths", type=Path, nargs="+")
    ap.add_argument("--per-band", type=int, default=25_000)
    a = ap.parse_args()
    if a.step == "candidates":
        candidates(*a.paths, a.per_band)
    else:
        {"engine": engine, "humans": humans, "report": report}[a.step](*a.paths)


if __name__ == "__main__":
    main()
