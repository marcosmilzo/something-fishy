"""Do honest players have a stable playing style? Can we match a player's first five months to his last five by his choices alone?

    uv run python scripts/analysis/style_match.py | tee data/analysis/style/match.txt

How a choice is measured: docs/playing-style.md. 28 trusted pilot players, 100 blitz games each, 10 in each of 10 months, positions not yet decided.
Profile = three numbers (trades, pawns, attack): how much more often than expected he chose such a move, among about equally good ones, expected by
Allie for his rating (Maia-3 next to it). What goes along with rating is taken out (straight line over the players), or rating alone would do the matching.
Each habit is scaled by its spread over the players. A player's last half is matched to the nearest first half of all 28.

Reading, fixed before the run (2026-12-27), Allie: a stable style is there if at least 5 of 28 are matched right (luck gives 1; 5 or more happens by luck in
fewer than 1 in 100 cases). Fewer: we stop there, as agreed.
Side results: how near the right player comes in the ranking (50% = luck); one habit at a time; below and above 1400; odd against even games (same months:
if that fails too, 100 games are too few, not the style unstable); only moves after move 15, since the same openings could make a player look the same
because of the model's own mistakes there.
Control: choices drawn from Allie's own chances, on the same positions: must give luck.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import numpy as np
import polars as pl
from dated_pilot_evidence import KEYS, NEAR, P, pilot
from scipy.stats import spearmanr

from fishy.eval.patterns import holm
from fishy.models.correction import win

HABITS, VALUE = ["trades", "pawns", "attack"], {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 99}
SAVE = Path("data/analysis/style/options.parquet")


def kinds(job):
    """For each of the given moves: trade, pawn, attack (1 or 0)."""
    fen, moves = job
    b, out = chess.Board(fen), []
    zone = chess.SquareSet(chess.BB_KING_ATTACKS[b.king(not b.turn)])
    for text in moves:
        m = chess.Move.from_uci(text)
        man, taken = b.piece_type_at(m.from_square), b.piece_type_at(m.to_square)
        before = len(b.attacks(m.from_square) & zone)
        same = taken is not None and taken != chess.PAWN and abs(VALUE[taken] - VALUE[man]) <= 1
        b.push(m)
        trade = same and any(r.to_square == m.to_square for r in b.generate_legal_captures())
        attack = b.is_check() or (man != chess.PAWN and len(b.attacks(m.to_square) & zone) > before)
        b.pop()
        out.append([trade, man == chess.PAWN and taken is None and not b.is_en_passant(m), attack])
    return np.array(out, float).ravel().tolist()


def prepare():
    d = pilot()
    for name in ("allie", "maia3"):
        d = d.join(pl.concat([pl.read_parquet(f, columns=[*KEYS, name]) for f in sorted((P / name).glob("part_*.parquet"))]), on=KEYS, how="left", maintain_order="left")
        assert not d[name].null_count()
    d = d.filter(pl.col("values").list.first().abs() <= 600)
    near = []
    for moves, v in zip(d["moves"].to_list(), d["values"].to_list(), strict=True):
        w = win(v)
        near.append([m for m, x in zip(moves, w, strict=True) if w.max() - x <= NEAR])
    d = d.with_columns(near=pl.Series(near)).filter(pl.col("near").list.len() >= 2)
    total = len(d)
    d = d.filter(pl.col("near").list.contains(pl.col("played")))
    print(f"{total} positions with a real choice; he played one of the good moves in {len(d)}")
    with ProcessPoolExecutor(3) as pool:
        k = list(pool.map(kinds, zip(d["fen"].to_list(), d["near"].to_list(), strict=True), chunksize=1000))
    out = {"kinds": k}
    for name in ("allie", "maia3"):
        out[name] = [[json.loads(t).get(m, 0.0) + 1e-9 for m in n] for t, n in zip(d[name], d["near"], strict=True)]
    d = d.select("player", "game", "month", "date", "time", "ply", "elo", "played", "near").with_columns(**{a: pl.Series(b) for a, b in out.items()})
    d.write_parquet(SAVE)
    return d


def main():
    d = pl.read_parquet(SAVE) if SAVE.exists() else prepare()
    rng = np.random.default_rng(0)
    who, players = d["player"].to_numpy(), sorted(set(d["player"]))
    number = np.array([players.index(p) for p in who])
    rating = np.array([d.filter(pl.col("player") == p)["elo"].mean() for p in players])
    month = d.select(pl.col("month").rank("dense").over("player"))["month"].to_numpy()
    game = d.select(pl.col("game").rank("dense").over("player"))["game"].to_numpy()
    kind = [np.array(k).reshape(-1, 3) for k in d["kinds"].to_list()]
    at = [n.index(m) for n, m in zip(d["near"].to_list(), d["played"].to_list(), strict=True)]

    def surprise(model, play=None):
        """Per choice and habit: played such a move (1 or 0) minus the chance of one, and the variance that luck gives."""
        x, v = np.empty((len(kind), 3)), np.empty((len(kind), 3))
        for i, (k, p) in enumerate(zip(kind, d[model].to_list(), strict=True)):
            p = np.array(p) / sum(p)
            want = p @ k
            x[i] = k[at[i] if play is None else np.searchsorted(np.cumsum(p), play[i] * 0.999999)] - want
            v[i] = want * (1 - want)
        return x, v

    def profile(x, v, rows):
        n = np.array([np.bincount(number[rows], v[rows, h], len(players)) for h in range(3)]).T
        s = np.array([np.bincount(number[rows], x[rows, h], len(players)) for h in range(3)]).T
        z = s / np.maximum(n, 1e-9)  # above expected, as a shift in log chance: comparable between positions
        c = np.c_[np.ones(len(players)), rating]
        return z - c @ np.linalg.lstsq(c, z, rcond=None)[0]

    def match(a, b, habits=(0, 1, 2)):
        a, b = a[:, habits] / a[:, habits].std(0), b[:, habits] / b[:, habits].std(0)
        far = np.sqrt(((b[:, None] - a[None]) ** 2).sum(2))
        place = (far < np.diag(far)[:, None]).sum(1)  # 0 = matched right
        return place == 0, 1 - place / (len(players) - 1)

    halves = {"months": (month <= 5, month > 5), "odd and even games": (game % 2 == 0, game % 2 == 1)}
    x, v = surprise("allie")
    print(f"{len(d)} choices of {len(players)} players, {len(d) / len(players):.0f} each; choices where the habit was open: " + ", ".join(f"{h} {(v[:, i] > 0.01).mean():.0%}" for i, h in enumerate(HABITS)))
    print("how often he chose such a move / expected by Allie: " + ", ".join(f"{h} {np.mean([k[a][i] for k, a in zip(kind, at, strict=True)]):.1%} / {np.mean([k[a][i] for k, a in zip(kind, at, strict=True)]) - x[:, i].mean():.1%}" for i, h in enumerate(HABITS)))
    print("\n| Expected by | Split | Moves | Matched right, of 28 | p by luck | Place of the right player (50% = luck) | below 1400, right | 1400 and up, right |\n|---|---|---|---:|---:|---:|---:|---:|")
    low, late, result = rating < 1400, d["ply"].to_numpy() >= 30, {}

    def row(model, x, v, split, only, text):
        a, b = (profile(x, v, r & only) for r in halves[split])
        right, place = match(a, b)
        luck = np.array([match(a, b[rng.permutation(len(b))])[0].sum() for _ in range(5000)])
        p = (1 + (luck >= right.sum()).sum()) / 5001
        print(f"| {model} | {split} | {text} | {right.sum()} | {p:.4f} | {place.mean():.0%} | {right[low].sum()} of {low.sum()}, place {place[low].mean():.0%} | {right[~low].sum()} of {(~low).sum()}, place {place[~low].mean():.0%} |")
        return a, b, right.sum()

    everything = np.ones(len(d), bool)
    for model in ("allie", "maia3"):
        y, u = (x, v) if model == "allie" else surprise(model)
        for split in halves:
            for only, text in ((everything, "all"), (late, "after move 15")):
                result[model, split, text] = row(model, y, u, split, only, text)
    fake = [match(*(profile(*f, r) for r in halves["months"])) for f in (surprise("allie", rng.random(len(d))) for _ in range(40))]
    print(f"\nControl, choices drawn from Allie's own chances: {np.mean([f[0].sum() for f in fake]):.1f} of 28 right on average, place {np.mean([f[1].mean() for f in fake]):.0%}")

    print("\n## One habit at a time (Allie, first against last five months)\n| Habit | Likeness of the halves (rank correlation) | p corrected | below 1400 | 1400 and up |\n|---|---:|---:|---:|---:|")
    a, b, hits = result["allie", "months", "all"]
    r = [spearmanr(a[:, h], b[:, h]) for h in range(3)]
    p = holm(np.array([q.pvalue for q in r]))
    for h, name in enumerate(HABITS):
        print(f"| {name} | {r[h].statistic:+.2f} | {p[h]:.4f} | {spearmanr(a[low, h], b[low, h]).statistic:+.2f} | {spearmanr(a[~low, h], b[~low, h]).statistic:+.2f} |")
    print(f"\nReading: {hits} of 28 matched right with Allie (at least 5 needed): {'a stable style is there' if hits >= 5 else 'not clearly better than guessing, we stop here'}")


if __name__ == "__main__":
    main()
