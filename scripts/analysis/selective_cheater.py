"""A cheater who takes help only 1, 2 or 3 times per game: what does he gain at critical moments, and do we notice him?

    uv run python scripts/analysis/selective_cheater.py --detector allie | tee data/analysis/selective/allie.txt        # or maia3
    ... --helper first      he always plays the engine's first choice, instead of choosing among near-equal moves as a person would

Pilot: 28 trusted players, 100 dated blitz games each. In his last N games the cheater replaces 1, 2 or 3 moves per game: at the most critical moments
(highest stakes of that game) or at random ones. Only positions not yet decided. The choice of the most critical moments looks at the whole game, which a
real cheater cannot do: best case for him.
Kept apart on purpose: the detector uses one human model, the cheater picks his moments and his moves with the OTHER one, so that he does not share the
detector's own idea of what is critical and what looks human.
Also tested, no cheating at all: a player 400 rating points stronger than his account (dated_pilot_models.py --stronger 400: Maia-3's corrected chances), from the
same game on. As a control the same with Maia-3 at his real rating: shows what replacing a person by Maia-3 does by itself.

Three scores from the same evidence per move (docs/human-evidence.md):
  all moves    every move counts the same (as in dated_pilot_evidence.py)
  critical     only the 3 moves of each game with the highest stakes by the detector's model
  contrast     average evidence at those 3 moves minus average at the game's other moves (evidence with an assumed help share of a quarter)
A. Did he change?  against his own earlier games.   B. Is he unusual?  against other honest players of nearly the same rating (contrast: after taking away
what is normal at that rating). Lines at 1%, made as in dated_pilot_evidence.py.

Reading, fixed before the run (2026-12-27), detector Allie, helper "person", question B, 50 games, 2 critical moves per game:
  1. critical against all moves: critical is better only if the whole 95% range of the difference in players noticed is above zero.
  2. contrast works if it notices at least half of the selective cheaters AND flags at most 10% of the players who are 400 points stronger.
Everything else is a side result. Ranges: players drawn again 4,000 times. Gain = winning chance (points) lost by the move really played minus that lost by
the helped move, added up over a game; an upper bound, because gains in one game can overlap.

Added after the first run (2026-12-27), whose results looked too good (almost everything 100%, so reading 1 could not tell the scores apart). That
cheater knows the critical moments exactly and always plays a good move there, however hard to find. The claims rest on these harder ones:
  by feel            third way to choose moments: drawn with a chance proportional to the stakes, so often a less critical one
  --helper careful   takes help only where a near-equal move exists that a player of his rating finds at least 1 time in 10, and only plays such moves
  --helper real      no made-up move: the helped move gets the evidence of a real helped ChessFraud move, from a position with similar stakes and a
                     first choice about as easy to find (helper_realism.py). No gain can be measured for him
Reading for them, fixed before their run, detector Allie, "by feel", question B: 1. at 1 move per game over 50 games; 2. at 2 moves per game over 50 games.
Same conditions as above. Each harder helper is read on its own; a result counts only if it holds for both.
Limits: made-up help, the opponent's replies do not change, 28 players cannot confirm a 1% line, nobody from 2400 up.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import load as lichess
from correction_blitz import options as lichess_options
from dated_pilot_evidence import (
    KEYS,
    MIN_AFTER,
    NEAR,
    P,
    pilot,
    score_a,
    score_b,
    shares,
)

from fishy.models.correction import Options, blitz_chances, win
from fishy.models.human_evidence import RATES, evidence_of_all

DETECTOR = sys.argv[sys.argv.index("--detector") + 1] if "--detector" in sys.argv else "allie"
HELPER = sys.argv[sys.argv.index("--helper") + 1] if "--helper" in sys.argv else "person"
OTHER = {"allie": "maia3", "maia3": "allie"}[DETECTOR]
PLACES, FINDABLE = ("critical", "by feel", "random"), 0.1
TOP, SHUFFLES, DRAWS, QUARTER = 3, 400, 20, RATES.index(0.25)
SCORES = ["all moves", "critical", "contrast"]


def parts(folder, name):
    return pl.concat([pl.read_parquet(f, columns=[*KEYS, name]) for f in sorted((P / folder).glob("part_*.parquet"))])


def read(what):
    """Per pilot position. what = a model: stakes, evidence of the move played and of the engine's five, chances of those five.
    what = 'plus400' or 'same': a move drawn from Maia-3 at that rating, 20 times: its place in the detector's table of all legal moves (evidence)."""
    d = pilot()
    folder, name = {"plus400": ("maia3_plus400", "maia3"), "same": ("maia3", "maia3")}.get(what, (what, what))
    d = d.join(parts(folder, name).rename({name: "text"}), on=KEYS, how="left", maintain_order="left")
    assert not d["text"].null_count(), f"{what} not complete"
    args = d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list()
    o = Options.read(d["text"].to_list(), args[0], args[1], d["elo"].to_numpy() + 400 * (what == "plus400"), *args[3:])
    ends = np.r_[o.start[1:], len(o.moves)]
    if what in ("allie", "maia3"):
        chance = blitz_chances(o, what)
        e, five = evidence_of_all(o, chance), np.full((len(d), 11), np.nan)
        five[:, 0] = e[o.played]
        for i, best in enumerate(args[0]):
            where = {m: k for k, m in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
            five[i, 1 : 1 + len(best)] = [e[where[m]] for m in best]
            five[i, 6 : 6 + len(best)] = [chance[where[m]] for m in best]
        return o.stakes(chance), five
    det = Options.read(d.join(parts(DETECTOR, DETECTOR), on=KEYS, how="left", maintain_order="left")[DETECTOR].to_list(), *args)
    e = evidence_of_all(det, blitz_chances(det, DETECTOR))
    dends = np.r_[det.start[1:], len(det.moves)]
    chance = blitz_chances(o, "maia3")
    rng, out = np.random.default_rng(1), np.empty((len(d), DRAWS))
    for i in range(len(d)):
        where = dict(zip(det.moves[det.start[i] : dends[i]], e[det.start[i] : dends[i]], strict=True))
        p = chance[o.start[i] : ends[i]]
        pick = np.minimum(np.searchsorted(np.cumsum(p), rng.random(DRAWS) * p.sum()), len(p) - 1)
        out[i] = [where[o.moves[o.start[i] + k]] for k in pick]
    return out


def rank_in_game(value, gid, open_):
    """0 = highest value of the game among the open positions; decided positions come last."""
    order = np.lexsort((-np.where(open_, value, -np.inf), gid))
    start = np.r_[0, np.flatnonzero(np.diff(gid)) + 1]
    out = np.empty(len(gid), int)
    out[order] = np.arange(len(gid)) - np.repeat(start, np.diff(np.r_[start, len(gid)]))
    return np.where(open_, out, 9999)


def per_game(e, high, open_, gid, games, normal=None):
    """The three scores per game: sums (shares, games) and how many units each game counts for."""
    s, low = shares(e), open_ & ~high

    def add(x):
        return np.bincount(gid, x, games)

    n_high, n_low = add(high.astype(float)), add(low.astype(float))
    both = (n_high > 0) & (n_low > 0)
    gap = np.where(both, add(s[QUARTER] * high) / np.maximum(n_high, 1) - add(s[QUARTER] * low) / np.maximum(n_low, 1), 0)
    if normal is not None:
        gap = np.where(both, gap - normal, 0)
    return {"all moves": (np.array([add(r * open_) for r in s]), n_high + n_low), "critical": (np.array([add(r * high) for r in s]), n_high), "contrast": (gap[None], both.astype(float))}


def main():
    rng = np.random.default_rng(0)
    with ProcessPoolExecutor(2) as pool:
        (stakes, table), (other_stakes, other_table), strong, same = pool.map(read, (DETECTOR, OTHER, "plus400", "same"))
    d = pilot()
    gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    g = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first())
    who, elo, G, rows = g["player"].to_numpy(), g["elo"].to_numpy(), len(g), np.arange(len(d))
    index = [np.flatnonzero(who == p) for p in dict.fromkeys(who)]
    age = np.concatenate([np.arange(len(i))[::-1] for i in index])[gid]
    values = np.array([list(v) + [np.nan] * (5 - len(v)) for v in d["values"]], float)
    w = win(values)
    cost, open_ = np.nanmax(w, 1, keepdims=True) - w, np.abs(values[:, 0]) <= 600
    allowed = np.nan_to_num(cost, nan=99) <= NEAR
    if HELPER == "careful":
        allowed &= np.nan_to_num(other_table[:, 6:]) >= FINDABLE
    possible = open_ & allowed.any(1)
    weight = np.cumsum(np.where(allowed, np.nan_to_num(other_table[:, 6:]) + 1e-9, 0), 1)
    weight /= np.maximum(weight[:, -1:], 1e-12)
    played_cost = np.maximum(0, w[:, 0] - win(d["played_cp"].to_numpy()))
    high = rank_in_game(stakes, gid, open_) < TOP
    wanted = rank_in_game(other_stakes, gid, possible)
    if HELPER == "real":
        true = pl.read_parquet("data/analysis/real_helped_moves.parquet")
        cuts = np.quantile(true["stakes"], (0.25, 0.5, 0.75, 0.9)), np.quantile(true["first"], (1 / 3, 2 / 3))
        det_stakes, det_first = (stakes, table) if DETECTOR == "allie" else (other_stakes, other_table)  # the saved ones are Allie's
        theirs = 3 * np.searchsorted(cuts[0], true["stakes"]) + np.searchsorted(cuts[1], true["first"])
        ours = 3 * np.searchsorted(cuts[0], det_stakes) + np.searchsorted(cuts[1], np.nan_to_num(det_first[:, 6]))
        same_kind = [np.flatnonzero(theirs == k) for k in range(15)]
        have = np.array([len(x) for x in same_kind])
        print(f"real helped moves per kind of position: {have.tolist()}; open pilot positions of a kind with fewer than 20: {(have[ours[open_]] < 20).mean():.1%}")
        lookup = np.zeros((15, have.max()), int)
        for k, x in enumerate(same_kind):
            lookup[k, : len(x)] = x
        possible = possible & (have[ours] >= 20)
        wanted, true = rank_in_game(other_stakes, gid, possible), true[DETECTOR].to_numpy()

    h = pl.concat([lichess("fit"), lichess("test")]).filter(pl.col("elo") < 2400).sort(KEYS)
    o = lichess_options(h, DETECTOR)
    chance = blitz_chances(o, DETECTOR)
    e, key = evidence_of_all(o, chance)[o.played], h.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    pool_open = np.ones(len(h), bool)  # already without decided positions
    pool_high = rank_in_game(o.stakes(chance), key, pool_open) < TOP
    pool_elo = h.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first())["elo"].to_numpy()
    raw = per_game(e, pool_high, pool_open, key, len(pool_elo))["contrast"]
    fit = np.polyfit(pool_elo[raw[1] > 0], raw[0][0][raw[1] > 0], 1)
    pool_scores = per_game(e, pool_high, pool_open, key, len(pool_elo), np.polyval(fit, pool_elo))
    normal = np.polyval(fit, elo)

    def measure(evidence):
        return per_game(evidence, high, open_, gid, G, normal)

    honest = measure(table[:, 0])
    print(f"detector {DETECTOR}, cheater chooses with {OTHER}, helper {HELPER}; {len(index)} players, {G} games, {open_.sum()} open moves; {len(pool_elo)} other honest games")
    print(f"the cheater's 3 most critical moments are among the detector's 3: {(high & (wanted < TOP)).sum() / (wanted < TOP).sum():.0%}")
    print(f"normal contrast at 1000 / 1500 / 2000: {np.polyval(fit, 1000):+.3f} / {np.polyval(fit, 1500):+.3f} / {np.polyval(fit, 2000):+.3f}")

    def kind(name):
        return "credit" if name == "contrast" else "evidence"  # the shared functions treat one-row scores as 'credit'

    line, spread, spread_pool = {}, {}, {}
    print("\nHonest players above the line, real order (0.3 expected of 28):")
    for name in SCORES:
        (s, n), (ps, pn) = honest[name], pool_scores[name]
        # spread per unit: for sums over moves from games, var(sum) / moves
        spread[name] = [np.sqrt(np.var(r[n > 0] - n[n > 0] * r.sum() / n.sum()) / n[n > 0].mean()) for r in s]
        spread_pool[name] = [np.sqrt(np.var(r[pn > 0] - pn[pn > 0] * r.sum() / pn.sum()) / pn[pn > 0].mean()) for r in ps]
        a0, b0 = [], []
        for i in index:
            order = np.argsort(rng.random((SHUFFLES, len(i))), 1)
            a0.append(score_a(kind(name), s[:, i][:, order], n[i][order], spread[name]))
            near = np.argsort(np.abs(pool_elo[None] - elo[i][:, None]), 1)[:, :80]
            order = near[np.arange(len(i)), rng.integers(0, 80, (SHUFFLES, len(i)))]
            b0.append(score_b(kind(name), ps[:, order], pn[order], spread_pool[name]))
        line[name] = np.quantile(np.concatenate(a0), 0.99), np.quantile(np.concatenate(b0), 0.99)
        a = [score_a(kind(name), s[:, i], n[i], spread[name]) > line[name][0] for i in index]
        b = [score_b(kind(name), s[:, i], n[i], spread_pool[name]) > line[name][1] for i in index]
        print(f"  {name}: changed {sum(a)}, unusual {sum(b)}")

    def flagged(evidence):
        m, out = measure(evidence), {}
        for name in SCORES:
            s, n = m[name]
            out["A", name] = [score_a(kind(name), s[:, i], n[i], spread[name]) > line[name][0] for i in index]
            out["B", name] = [score_b(kind(name), s[:, i], n[i], spread_pool[name]) > line[name][1] for i in index]
        return out

    draw = rng.integers(0, len(index), (4000, len(index)))

    def said(v, sign="", digits=0):
        lo, hi = np.percentile(v[draw].mean(1), [2.5, 97.5])
        return f"{v.mean():{sign}.{digits}f} ({lo:{sign}.{digits}f} to {hi:{sign}.{digits}f})"

    def moment(k, where):
        """Which moves get help: the k most critical of each game, or k random open ones."""
        if where == "critical":
            return wanted < k
        feel = np.log(np.maximum(other_stakes, 1e-6)) if where == "by feel" else 0
        return rank_in_game(feel + rng.gumbel(size=len(d)), gid, possible) < k  # drawn with a chance proportional to the stakes, or all alike

    def pick():
        return np.ones(len(d), int) if HELPER == "first" else (rng.random(len(d))[:, None] > weight).sum(1) + 1

    def evidence_with_help():
        if HELPER == "real":
            return true[lookup[ours, (rng.random(len(d)) * have[ours]).astype(int)]]
        return table[rows, np.minimum(pick(), 5)]

    size = np.array([len(i) for i in index])
    print("\n## What does the help gain? Points of winning chance per game, average over all games")
    print("| Moves helped per game | At critical moments | By feel | At random moments |\n|---:|---:|---:|---:|")
    owner = np.repeat(np.arange(len(index)), size)[gid]
    for k in (1, 2, 3) if HELPER != "real" else ():
        cells = []
        for where in PLACES:
            x = np.mean([np.bincount(owner, np.where(moment(k, where), played_cost - cost[rows, np.minimum(pick(), 5) - 1], 0), len(index)) / size for _ in range(DRAWS)], 0)
            cells.append(said(x, "+", 1))
        print(f"| {k} | " + " | ".join(cells) + " |")

    results = {}
    cases = [(f"{k} per game, {where}", k, where) for k in (1, 2, 3) for where in PLACES] + [("no help: 400 points stronger", 0, strong), ("no help: Maia-3 at his rating", 0, same)]
    for games in (10, 20, 50, 100):
        for label, k, where in cases:
            seen = {}
            for j in range(DRAWS):
                if k:
                    x = np.where(moment(k, where) & (age < games), evidence_with_help(), table[:, 0])
                else:
                    x = np.where(age < games, where[:, j], table[:, 0])
                for key_, v in flagged(x).items():
                    seen.setdefault(key_, []).append(v)
            for key_, v in seen.items():
                results[games, label, *key_] = 100 * np.mean(v, 0)
    for q, title in (("A", "Did he change?"), ("B", "Is he unusual?")):
        print(f"\n## {q}. {title} Players above the line (%)\n| Last games | What happens in them | " + " | ".join(SCORES) + " |\n|---:|---|" + "---:|" * len(SCORES))
        for games in (10, 20, 50, 100):
            if q == "A" and games == 100:
                continue
            for label, *_ in cases:
                print(f"| {games} | {label} | " + " | ".join(said(results[games, label, q, s]) for s in SCORES) + " |")
    where = "critical" if HELPER in ("person", "first") else "by feel"
    one, two = (50, f"{2 if where == 'critical' else 1} per game, {where}", "B"), (50, f"2 per game, {where}", "B")
    print(f"\nReading 1, critical minus all moves, {one[1]}: {said(results[*one, 'critical'] - results[*one, 'all moves'], '+')}; contrast minus all moves: {said(results[*one, 'contrast'] - results[*one, 'all moves'], '+')}")
    s = results[50, "no help: 400 points stronger", "B", "contrast"]
    print(f"Reading 2, contrast, {two[1]}: selective cheaters noticed {said(results[*two, 'contrast'])} (at least 50 needed); stronger players flagged {said(s)} (at most 10 allowed)")
    assert MIN_AFTER <= 10


if __name__ == "__main__":
    Path("data/analysis/selective").mkdir(exist_ok=True)
    main()
