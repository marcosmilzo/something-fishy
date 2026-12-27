"""Do STRONG players have a lasting style, seen with more habits and more games than in style_match.py?

    uv run python scripts/analysis/style_strong.py prepare            # a few minutes, 3 processes
    uv run python scripts/analysis/style_strong.py | tee data/analysis/style/strong.txt

Second look, wished by the owner (2026-12-27): stronger players only. 17 habits (src/fishy/features/style.py). Two sets of players:
A  Masters over the board (Lumbra's Gigabase, the games already unpacked, 2015 to 2024): everybody with 80 games or more and a mean rating of 2300 or more.
   About 400 games each, spread evenly over his years (more for those who often met each other). Moves 16 to 40, so the opening does not count.
   Expected: a simple model of what strong players choose given the legal moves (weights for the habits, fitted on the games' other players), then minus
   what others did after the same opening (first two characters of the ECO code) with the same colour. No engine here: so skill can mix with taste.
B  The 15 pilot players of Lichess blitz from 1400 up: choices among about equally good moves, compared with Allie, as in the first test but all 17 habits.
Per player and half (by date): how much more often than expected he chose each kind of move, as a shift in log chance. What goes along with rating is taken
out over all halves. Habits count by how steady they are from game to game (noise measured inside the halves). Last half goes to the nearest first half.

Reading, fixed before the run (2026-12-27):
1. A lasting style is there if at least 5 players are matched right, first to last half, in A (luck gives 1; 5 or more in fewer than 1 in 100 cases).
2. It is not the opening if, in A, the first half's White games also lead to the last half's Black games: right player nearer than by luck, p below 0.05.
3. It can serve us online if B also reaches 5. If only A does, style is real but needs more games or stronger players than we have online.
Side results: fewer games per half (is 50 enough, as in the pilot?); slow games against fast ones; how much style drifts with the years; how often somebody
else playing the second half would stand out; which habits are the steady ones.
Control: every game given to a random player of the set: must give luck.
Limits: A has about 25 players, chosen because they met the players of the Niemann report, many of them young and improving fast; Niemann is one of them.
"""

import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import numpy as np
import polars as pl
from scipy.optimize import minimize
from style_strong_look import games

from fishy.features.style import HABITS, habits

D, H = Path("data/analysis/style"), len(HABITS)
FAST = re.compile("blitz|rapid|bullet|armageddon|speed", re.IGNORECASE)
TOKEN = re.compile(r"\{[^}]*\}|\([^)]*\)|\$\d+|\d+\.+|1-0|0-1|1/2-1/2|\*")


def options(job):
    """Moves 16 to 40 of a game: habits of every legal move, the played one first."""
    text, both = job
    b, out = chess.Board(), []
    for ply, san in enumerate(TOKEN.sub(" ", text).split()):
        try:
            m = b.parse_san(san)
        except ValueError:
            break
        if 30 <= ply < 80 and (both or ply % 2 == job[1]) and b.legal_moves.count() > 1:
            out.append((ply, habits(b, [m, *(q for q in b.legal_moves if q != m)])))
        b.push(m)
    return out


def surprise(k, p):
    """Played minus expected, and the variance luck gives. Played move is the first row."""
    want = p @ k
    return np.r_[k[0] - want, want * (1 - want)]


def scored(job):
    text, w = job
    rows = []
    for ply, k in options((text, True)):
        e = np.exp(k @ w - (k @ w).max())
        rows.append((ply, surprise(k, e / e.sum())))
    return rows


def prepare():
    everything = sorted(games(), key=lambda g: g[0]["Date"])
    have, elo = defaultdict(list), defaultdict(list)
    for i, (t, _) in enumerate(everything):
        for c in ("White", "Black"):
            if who := t.get(f"{c}FideId"):
                have[who].append(i)
                elo[who] += [int(t[f"{c}Elo"])] if t.get(f"{c}Elo", "0") not in ("", "0") else []
    main = {w for w, g in have.items() if len(g) >= 80 and elo[w] and np.mean(elo[w]) >= 2300}
    chosen = sorted({have[w][j] for w in main for j in np.unique(np.linspace(0, len(have[w]) - 1, 400).astype(int))})
    left = sorted(set(range(len(everything))) - set(chosen))
    rng = np.random.default_rng(0)
    print(f"{len(main)} players, {len(chosen)} games", flush=True)
    with ProcessPoolExecutor(3) as pool:
        # weights of the simple model: other players' moves in games that are not used below
        fit = []
        for i in rng.choice(left, 1500, replace=False):
            t = everything[i][0]
            side = [c for c in ("White", "Black") if t.get(f"{c}FideId") not in main]
            if side:
                fit.append((everything[i][1], 0 if side[0] == "White" else 1))
        sets = [k for part in pool.map(side_only, fit, chunksize=20) for _, k in part]
        size = max(len(k) for k in sets)
        x, there = np.zeros((len(sets), size, H), np.float32), np.zeros((len(sets), size), bool)
        for i, k in enumerate(sets):
            x[i, : len(k)], there[i, : len(k)] = k, True

        def loss(w):
            s = np.where(there, x @ w.astype(np.float32), -1e9)
            top = s.max(1, keepdims=True)
            e = np.exp(s - top)
            p = e / e.sum(1, keepdims=True)
            g = x[:, 0].sum(0) - np.einsum("ij,ijk->k", p, x)
            return float((top[:, 0] + np.log(e.sum(1)) - s[:, 0]).mean() + 1e-4 * w @ w), -g / len(x) + 2e-4 * w

        w = minimize(loss, np.zeros(H), jac=True, method="L-BFGS-B").x
        print(f"model fitted on {len(sets)} moves of others: " + ", ".join(f"{h} {v:+.2f}" for h, v in zip(HABITS, w, strict=True)), flush=True)
        del x, there, sets
        rows = defaultdict(list)
        for i, part in zip(chosen, pool.map(scored, [(everything[i][1], w) for i in chosen], chunksize=20), strict=True):
            t = everything[i][0]
            for ply, v in part:
                c = "Black" if ply % 2 else "White"
                rows["player"].append(t.get(f"{c}FideId") or t[c])
                rows["name"].append(t[c])
                rows["elo"].append(int(t.get(f"{c}Elo") or 0))
                rows["game"].append(i)
                rows["date"].append(t["Date"])
                rows["fast"].append(bool(FAST.search(t["Event"])))
                rows["white"].append(c == "White")
                rows["eco"].append(t.get("ECO", "?")[:2])
                rows["ply"].append(ply)
                rows["v"].append(v.astype(np.float32).tolist())
    d = pl.DataFrame(rows).with_columns(main=pl.col("player").is_in(list(main)))
    d.write_parquet(D / "strong.parquet")
    print(f"{len(d)} moves, {d['main'].sum()} of the main players")


def side_only(job):
    return options((job[0], False)) if job[1] == 0 else [(p, k) for p, k in options((job[0], True)) if p % 2 == 1]


class Set:
    """Sums per player and game, ready to be split in halves."""

    def __init__(self, player, game, elo, x, v):
        both = np.unique(np.c_[player, game], axis=0, return_inverse=True)
        self.n = len(both[0])
        self.player, at = both[0][:, 0].astype(int), both[1].ravel()
        self.first = np.unique(at, return_index=True)[1]  # one row of each game, to read its date and so on
        self.x = np.stack([np.bincount(at, x[:, h], self.n) for h in range(H)], 1)
        self.v = np.stack([np.bincount(at, v[:, h], self.n) for h in range(H)], 1)
        self.elo, self.people = elo[self.first], int(self.player.max()) + 1

    def profile(self, rows):
        """Shift per habit, its noise (covariance from game to game), mean rating."""
        z, noise, elo = np.zeros((self.people, H)), np.zeros((self.people, H, H)), np.zeros(self.people)
        for p in range(self.people):
            at = np.flatnonzero(rows & (self.player == p))
            total = self.v[at].sum(0) + 1  # a little pull to zero for rare habits
            z[p] = self.x[at].sum(0) / total
            r = (self.x[at] - z[p] * self.v[at]) / total
            noise[p], elo[p] = r.T @ r, self.elo[at][self.elo[at] > 0].mean()
        return z, noise, elo


def distance(a, b):
    """Every last half (rows) against every first half, in units of noise."""
    z, elo = np.r_[a[0], b[0]], np.r_[a[2], b[2]]
    c = np.c_[np.ones(len(z)), (elo - elo.mean()) / 100]
    z = z - c @ np.linalg.lstsq(c, z, rcond=None)[0]
    noise = np.r_[a[1], b[1]].mean(0)
    noise = noise + 0.1 * np.diag(np.diag(noise))
    turn = np.linalg.cholesky(np.linalg.inv(noise))
    one, two = z[: len(a[0])] @ turn, z[len(a[0]) :] @ turn
    return ((two[:, None] - one[None]) ** 2).sum(2)


def judge(far, rng):
    n = len(far)
    place = 1 - (far < np.diag(far)[:, None]).sum(1) / (n - 1)
    order = [rng.permutation(n) for _ in range(20000)]
    rank = 1 - (far[:, None, :] < far[:, :, None]).sum(2) / (n - 1)  # place each player would get if he were the right one
    hits, mean = (place == 1).sum(), place.mean()
    luck = np.array([((rank[np.arange(n), o] == 1).sum(), rank[np.arange(n), o].mean()) for o in order])
    return hits, (1 + (luck[:, 0] >= hits).sum()) / 20001, mean, (1 + (luck[:, 1] >= mean).sum()) / 20001, place


def masters():
    d = pl.read_parquet(D / "strong.parquet")
    z = np.array(d["v"].to_list(), np.float32)
    x, v = z[:, :H].astype(float), z[:, H:].astype(float)
    # after the same opening with the same colour: what did others do? Pulled to zero when there are few moves
    key = d.select((pl.col("eco") + pl.col("white").cast(pl.String)).rank("dense"))["eco"].to_numpy().astype(int) - 1
    who = d.select(pl.col("player").rank("dense"))["player"].to_numpy().astype(int) - 1
    own = np.unique(np.c_[key, who], axis=0, return_inverse=True)[1].ravel()
    for h in range(H):
        a, b = np.bincount(key, x[:, h])[key] - np.bincount(own, x[:, h])[own], np.bincount(key, v[:, h])[key] - np.bincount(own, v[:, h])[own]
        x[:, h] -= v[:, h] * a / (b + 50)
    keep = d["main"].to_numpy()
    d, x, v = d.filter("main"), x[keep], v[keep]
    names = d.group_by("player").agg(pl.col("name").first()).sort("player")
    number = np.searchsorted(names["player"].to_numpy(), d["player"].to_numpy())
    s = Set(number, d["game"].to_numpy(), d["elo"].to_numpy().astype(float), x, v)
    g = d[s.first]
    return s, names["name"].to_list(), g["game"].to_numpy(), g["fast"].to_numpy(), g["white"].to_numpy(), number, d["game"].to_numpy(), x, v, d["elo"].to_numpy().astype(float)


def online(late=False):
    d = pl.read_parquet(D / "options.parquet")
    d = d.filter(pl.col("ply") >= 30) if late else d
    keys = ["player", "game", "ply"]
    d = d.join(pl.read_parquet("data/analysis/dated_pilot/positions.parquet", columns=[*keys, "fen"]).unique(keys), on=keys, how="left", maintain_order="left")
    assert not d["fen"].null_count()
    keep = d.group_by("player").agg(pl.col("elo").mean()).filter(pl.col("elo") >= 1400)["player"].to_list()
    d = d.filter(pl.col("player").is_in(keep))
    out = []
    for fen, near, played, p in d.select("fen", "near", "played", "allie").iter_rows():
        at = near.index(played)
        order = [at, *(i for i in range(len(near)) if i != at)]
        p = np.array(p)[order]
        out.append(surprise(habits(chess.Board(fen), [chess.Move.from_uci(near[i]) for i in order]), p / p.sum()))
    z = np.array(out)
    who = d.select(pl.col("player").rank("dense"))["player"].to_numpy().astype(int) - 1
    game = d.select(pl.struct("date", "time", "game").rank("dense"))["date"].to_numpy().astype(int)
    s = Set(who, game, d["elo"].to_numpy().astype(float), z[:, :H], z[:, H:])
    return s, game[s.first], d["ply"].to_numpy()[s.first]


def halves(s, order, rows=None):
    """First and last half of each player's games by date."""
    rows = np.ones(s.n, bool) if rows is None else rows
    early = np.zeros(s.n, bool)
    for p in range(s.people):
        at = np.flatnonzero(rows & (s.player == p))
        at = at[np.argsort(order[at], kind="stable")]
        early[at[: len(at) // 2]] = True
    return early & rows, ~early & rows


def main():
    rng = np.random.default_rng(0)
    s, names, game, fast, white, number, games_of, x, v, elo = masters()
    n = s.people
    print(f"A: {n} masters, {s.n} games ({np.bincount(s.player).min()} to {np.bincount(s.player).max()} each), {len(x)} moves")
    print("\n| Set | Compared | Matched right | p by luck | Place of the right player (50% = luck) | p by luck |\n|---|---|---:|---:|---:|---:|")

    def row(name, text, far):
        r = judge(far, rng)
        print(f"| {name} | {text} | {r[0]} of {len(far)} | {r[1]:.4f} | {r[2]:.0%} | {r[3]:.4f} |", flush=True)
        return r

    a, b = halves(s, game)
    pa, pb = s.profile(a), s.profile(b)
    far = distance(pa, pb)
    first = row("A masters", "**first half to last half**", far)
    colours = [distance(s.profile(a & white), s.profile(b & ~white)), distance(s.profile(a & ~white), s.profile(b & white))]
    second = row("A masters", "White early to Black late, and the other way (mean distance)", colours[0] + colours[1])
    odd = np.zeros(s.n, bool)
    for p in range(n):
        odd[np.flatnonzero(s.player == p)[::2]] = True
    row("A masters", "every other game, same years", distance(s.profile(odd), s.profile(~odd)))
    enough = [p for p in range(n) if min((fast & (s.player == p)).sum(), (~fast & (s.player == p)).sum()) >= 25]
    if len(enough) > 5:
        f, q = s.profile(fast | ~np.isin(s.player, enough)), s.profile(~fast | ~np.isin(s.player, enough))
        f, q = [tuple(t[enough] for t in y) for y in (q, f)]
        row("A masters", "slow games to fast games", distance(f, q))

    print("\nFewer games per half (A, mean of 30 draws):\n| Games per half | Matched right | Place |\n|---:|---:|---:|")
    for size in (20, 50, 100, 150):
        people = [p for p in range(n) if min((a & (s.player == p)).sum(), (b & (s.player == p)).sum()) >= size]
        res = []
        for _ in range(30):
            pick = np.zeros(s.n, bool)
            for p in range(n):
                for part in (a, b):
                    at = np.flatnonzero(part & (s.player == p))
                    pick[rng.choice(at, min(size, len(at)), replace=False)] = True
            one, two = s.profile(a & pick), s.profile(b & pick)
            t = distance(tuple(y[people] for y in one), tuple(y[people] for y in two))
            res.append(((np.argmin(t, 1) == np.arange(len(people))).sum(), (1 - (t < np.diag(t)[:, None]).sum(1) / (len(people) - 1)).mean()))
        print(f"| {size} | {np.mean([r[0] for r in res]):.1f} of {len(people)} | {np.mean([r[1] for r in res]):.0%} |")

    same, other = np.diag(far), far[~np.eye(n, dtype=bool)]
    print(f"\nSomebody else plays the second half (A, all games): distance to the own first half {np.median(same):.0f} for himself, {np.median(other):.0f} for another (middle values); "
          f"another is further away in {(other[:, None] > same[None]).mean():.0%} of the pairs; with the line where 1 of {n} honest players is above, {(other > np.sort(same)[-2]).mean():.0%} of the swaps stand out")

    print("\nDrift: six blocks of games in order, players with 390 games or more; distance beyond noise by how many blocks lie between")
    big = [p for p in range(n) if (s.player == p).sum() >= 390]
    block = np.full(s.n, -1)
    for p in big:
        at = np.flatnonzero(s.player == p)
        block[at[np.argsort(game[at], kind="stable")]] = np.arange(len(at)) * 6 // len(at)
    prof = [s.profile((block == k) | (block < 0)) for k in range(6)]
    noise = np.mean([q[1][big] for q in prof], axis=(0, 1))
    turn = np.linalg.cholesky(np.linalg.inv(noise + 0.1 * np.diag(np.diag(noise))))
    z = np.stack([q[0][big] @ turn for q in prof], 1)
    gap = {k: np.mean([((z[:, i] - z[:, i + k]) ** 2).sum(1).mean() for i in range(6 - k)]) for k in range(1, 6)}
    base = np.mean([((z[i, k] - z[j, k]) ** 2).sum() for k in range(6) for i in range(len(big)) for j in range(i)])
    print(f"{len(big)} players; " + ", ".join(f"{k} apart {g:.0f}" for k, g in gap.items()) + f"; two different players at the same time {base:.0f}; noise alone about {2 * np.trace(turn.T @ noise @ turn):.0f}")

    print("\nHabits in A, first half against last half (likeness over players, 1 = same order):")
    c = np.c_[np.ones(2 * n), np.r_[pa[2], pb[2]]]
    zz = np.r_[pa[0], pb[0]]
    zz = zz - c @ np.linalg.lstsq(c, zz, rcond=None)[0]
    like = [np.corrcoef(zz[:n, h], zz[n:, h])[0, 1] for h in range(H)]
    print(", ".join(f"{HABITS[h]} {like[h]:+.2f}" for h in np.argsort(like)[::-1]))
    print("\nPlayers matched right: " + "; ".join(names[p] for p in np.flatnonzero(first[4] == 1)))

    fake = []
    for _ in range(20):
        t = Set(rng.permutation(s.player), np.arange(s.n), s.elo, s.x, s.v)
        fa, fb = halves(t, game[t.first])
        r = distance(t.profile(fa), t.profile(fb))
        fake.append(((np.argmin(r, 1) == np.arange(n)).sum(), (1 - (r < np.diag(r)[:, None]).sum(1) / (n - 1)).mean()))
    print(f"\nControl, games given to random players: {np.mean([f[0] for f in fake]):.1f} of {n} right on average, place {np.mean([f[1] for f in fake]):.0%}")

    o, order, _ = online()
    print(f"\nB: {o.people} Lichess blitz players from 1400 up, {o.n} games\n| Set | Compared | Matched right | p by luck | Place of the right player | p by luck |\n|---|---|---:|---:|---:|---:|")
    a, b = halves(o, order)
    third = row("B online", "**first half to last half**", distance(o.profile(a), o.profile(b)))
    odd = np.zeros(o.n, bool)
    for p in range(o.people):
        odd[np.flatnonzero(o.player == p)[::2]] = True
    row("B online", "every other game, same months", distance(o.profile(odd), o.profile(~odd)))
    print(f"\nReading: 1. lasting style in masters: {'yes' if first[0] >= 5 else 'no'} ({first[0]} right). 2. not the opening: {'yes' if second[3] < 0.05 else 'no'} (p {second[3]:.4f}). 3. online: {'yes' if third[0] >= 5 else 'no'} ({third[0]} right)")


if __name__ == "__main__":
    prepare() if "prepare" in sys.argv else main()
