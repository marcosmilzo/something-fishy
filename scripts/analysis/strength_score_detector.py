"""Does our Strength Score catch artificial help in online games, next to Regan's method and move evidence?

    uv run python scripts/analysis/strength_score_detector.py | tee data/analysis/detectors/strength_detector.txt

Needs online.parquet (detector_positions.py) and online_values_300000.parquet (deep_values_pass.py online --nodes 300000).
2,239 rapid players without computers, one game each. Every player is scored by models fitted on other players only (five
groups of players in turn), so all of them can serve as honest test players. The line for "suspicious" is set on the honest scores.

Three made-up cheaters, who replace a share of their moves:
  same engine    the detector's own first choice (300,000 nodes): optimistic
  other search   the first choice of the old quick search (10,000 nodes, five lines): often another move than the detector's
  varied moves   any of the detector's five moves that costs at most 3 points of winning chance, picked at random

Detectors: best-move rate, Regan and move evidence as in detectors_test.py; and the Strength Score's average credit in three
versions: as it is; minus what honest players of that rating earn; minus what honest players of that rating earn in the same
kind of position (learned from the engine values of the position, never from the move played).
Ranges: 95%, from drawing the players again 300 times (models not refitted).
"""

import numpy as np
import polars as pl
from detectors_test import D, load
from sklearn.ensemble import HistGradientBoostingRegressor

from fishy.baselines import move_evidence as me
from fishy.baselines import regan as rg

FOLDS, DRAWS, BOOT, RATE, VARIED = 5, 5, 300, 4, 3
METHODS = ["best-move rate", "Regan", "move evidence", "Score as it is", "Score vs rating", "Score vs rating and position", "last + move evidence"]
rng = np.random.default_rng(0)


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


def tree():
    return HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, min_samples_leaf=60, random_state=0)


class Search:
    """What every detector expects in each decision, from models that never saw the player; then scores for any moves played."""

    def __init__(self, df: pl.DataFrame, fold: np.ndarray, elo: np.ndarray | None = None):
        """``elo``: the rating the account shows, if different from the real one. Models are always fitted on the real ratings."""
        self.game, self.top = df["g"].to_numpy(), df["values"].list.first().to_numpy().astype(float)
        self.n_games, n = int(self.game.max()) + 1, len(df)
        shown = df if elo is None else df.with_columns(elo=pl.Series(elo))
        self.in_regan, self.in_ev = np.abs(self.top) <= rg.MAX_ADVANTAGE, np.abs(self.top) <= me.MAX_ADVANTAGE
        self.p, self.e, self.v, self.q = (np.zeros(n) for _ in range(4))  # Regan: best move, loss, variance; evidence: best move
        self.c1, self.v1, self.c2, self.v2 = (np.zeros(n) for _ in range(4))  # expected credit and its variance, two versions
        self.null = np.zeros((self.n_games, 2))
        credit = self.credit(df["played_cp"].to_numpy())
        pos = self.position(df)
        real, seen = df["elo"].to_numpy().astype(float), shown["elo"].to_numpy().astype(float)
        cal = []
        for f in range(FOLDS):
            fit, i = fold != f, np.flatnonzero(fold == f)
            honest, new = df.filter(pl.Series(fit)), shown[i]
            regan, ev = rg.ReganModel.fit(honest), me.MoveEvidence.fit(honest)
            cal.append((*regan.offset, *regan.sigma, regan.corr))
            k = i[self.in_regan[i]]
            d = rg.prepare(shown[k])
            self.p[k], self.e[k], self.v[k] = rg.projections(d, *regan.skill(d.elo))
            self.q[i] = ev.match_probability(new)
            bands = ev._band(seen[i])
            self.null[self.game[i]] = [ev.null[b] for b in bands]
            # by rating only: smooth curves
            x, xs = real[fit] / 1000, seen[i] / 1000
            m = np.polyfit(x, credit[fit], 2)
            self.c1[i] = np.polyval(m, xs)
            self.v1[i] = np.polyval(np.polyfit(x, (credit[fit] - np.polyval(m, x)) ** 2, 1), xs)
            # by rating and position: boosted trees
            x, xs = np.c_[real, pos][fit], np.c_[seen, pos][i]
            m = tree().fit(x, credit[fit])
            self.c2[i] = m.predict(xs)
            self.v2[i] = np.maximum(tree().fit(x, (credit[fit] - m.predict(x)) ** 2).predict(xs), 1e-4)
        self.cal = np.mean(cal, 0)

    @staticmethod
    def position(df):
        """The position as the engine sees it: how good it is and how much each of the other four moves would cost."""
        v = np.array([list(x) + [-1000] * (5 - len(x)) for x in df["values"]], float)
        w = wp(v)
        return np.c_[w[:, 0], np.maximum(0, w[:, :1] - w[:, 1:]), df["n_legal"].to_numpy()]

    def credit(self, cp):
        return np.exp(-np.maximum(0, wp(self.top) - wp(cp)) / RATE)

    def sums(self, hit, cp):
        """Per game, everything the detectors add up over moves."""
        t = self.top / 100
        loss = rg.scale(t) - rg.scale(t - np.minimum(np.maximum(0, t - np.asarray(cp) / 100), rg.MAX_LOSS))
        r, c = self.in_regan, self.credit(cp)
        llr = np.where(self.in_ev[:, None], me.move_llr(self.q, hit), 0)
        columns = [r, r * (hit - self.p), r * self.p * (1 - self.p), r * (self.e - loss), r * self.v, *llr.T, self.in_ev,
                   np.ones(len(c)), c, c - self.c1, self.v1, c - self.c2, self.v2]
        return np.stack([np.bincount(self.game, np.asarray(x, float), self.n_games) for x in columns], 1)

    def scores(self, s, null=None, honest=None):
        """From sums of one or more games to one score per detector. ``honest``: honest scores, to put two detectors on one scale."""
        o1, o2, s1, s2, corr = self.cal
        with np.errstate(divide="ignore"):
            mm, asd = (s[:, 1] / np.sqrt(s[:, 2]) - o1) / s1, (s[:, 3] / np.sqrt(s[:, 4]) - o2) / s2
            db = np.logaddexp.reduce(s[:, 5:9] - np.log(4), axis=1) * me.DB
            if null is not None:
                db = (db - null[:, 0]) / null[:, 1]
            out = np.stack([mm, (mm + asd) / np.sqrt(2 + 2 * corr), db, s[:, 11] / s[:, 10], s[:, 12] / np.sqrt(s[:, 13]), s[:, 14] / np.sqrt(s[:, 15])], 1)
        ref = out if honest is None else honest
        both = (out[:, 5] - ref[:, 5].mean()) / ref[:, 5].std() + (out[:, 2] - ref[:, 2].mean()) / ref[:, 2].std()
        return np.c_[out, both]


def teams(games, band, size, repeats):
    """Made-up players: ``size`` random games of players from the same 200-point band."""
    if size == 1:
        return games[:, None]
    out = []
    for b in np.unique(band[games]):
        g = games[band[games] == b]
        for _ in range(repeats if len(g) >= size else 0):
            out.append(rng.permutation(g)[: len(g) // size * size].reshape(-1, size))
    return np.concatenate(out)


def enough_moves(t, honest):
    """Drop made-up players with too few moves for Regan (10) or move evidence (8)."""
    s = honest[t].sum(1)
    return t[(s[:, 0] >= 10) & (s[:, 9] >= me.MIN_MOVES)]


def caught(search, honest, cheats, games, band, size, repeats, fpr):
    """Share of each cheater's units above the honest line, one row per cheater."""
    t = enough_moves(teams(games, band, size, repeats), honest)
    null = search.null[t[:, 0]] if size == 1 else None
    h = search.scores(honest[t].sum(1), null)
    assert np.isfinite(h).all(), "undefined scores would make the honest line meaningless"
    cut = np.quantile(h, 1 - fpr, axis=0)
    return np.array([np.mean([(search.scores(d[t].sum(1), null, h[:, :6]) > cut).mean(0) for d in draws], 0) for draws in cheats]), h, cut


def main():
    old = load("online")
    ids = {g: i for i, g in enumerate(old["game"].unique(maintain_order=True))}
    old = old.with_columns(g=pl.col("game").replace_strict(ids))
    assert old.group_by("g").agg(pl.col("player").n_unique())["player"].max() == 1
    deep = (old.drop("values", "played_cp", "best", "rank").join(pl.read_parquet(f"{D}/online_values_300000.parquet"), on=["fen", "played"], maintain_order="left")
            .with_columns(best=pl.col("moves").list.first()).with_columns(rank=pl.when(pl.col("best") == pl.col("played")).then(1).otherwise(0)))
    assert len(deep) == len(old) and deep["values"].null_count() == 0 and (deep["fen"] == old["fen"]).all()
    players = old["player"].unique().sort().to_list()
    group = dict(zip(players, rng.permutation(len(players)) % FOLDS, strict=True))
    fold = np.array([group[p] for p in old["player"]])
    new, was = Search(deep, fold), Search(old, fold)
    band = old.group_by("g").agg(pl.col("elo").first() // 200 * 200).sort("g")["elo"].to_numpy()
    n = len(old)

    # the moves of each cheater, as the deep search sees them: is it the first choice, and what is it worth
    d_best, o_best = deep["best"].to_numpy(), old["best"].to_numpy()
    lines = [dict(zip(m, v, strict=True)) for m, v in zip(deep["moves"], deep["values"], strict=True)]
    fifth = np.array([min(x.values()) for x in lines])
    quick_cp = np.array([x.get(m, f) for x, m, f in zip(lines, o_best, fifth, strict=True)])
    near = [[m for m, v in x.items() if wp(max(x[b], v)) - wp(v) <= VARIED] for x, b in zip(lines, d_best, strict=True)]
    print(f"{n} decisions. Quick and deep search name the same best move in {(d_best == o_best).mean():.0%}; quick choice outside the deep five: {np.mean([m not in x for x, m in zip(lines, o_best, strict=True)]):.1%}")
    print(f"Varied moves: {np.mean([len(x) for x in near]):.1f} to choose from on average. Honest best-move rate, deep {(deep['rank'] == 1).mean():.1%}, quick {(old['rank'] == 1).mean():.1%}")

    def play(search, kind, share):
        """Sums per game for ``DRAWS`` random versions of this cheater."""
        out, base = [], deep if search is new else old
        hit0, cp0 = (base["rank"] == 1).to_numpy(), base["played_cp"].to_numpy()
        for _ in range(DRAWS):
            use = rng.random(n) < share
            if search is was:  # the quick search stored no names for its other moves: count them as worth its second choice (generous)
                same = d_best == o_best
                second = np.array([v[1] for v in old["values"]])
                hit, cp = same, np.where(same, was.top, np.where(d_best == old["played"].to_numpy(), cp0, second))
            elif kind == "same engine":
                hit, cp = np.ones(n, bool), new.top
            elif kind == "other search":
                hit, cp = d_best == o_best, quick_cp
            else:
                pick = [m[int(r * len(m))] for m, r in zip(near, rng.random(n), strict=True)]
                hit, cp = np.array(pick) == d_best, np.array([x[m] for x, m in zip(lines, pick, strict=True)])
            out.append(search.sums(np.where(use, hit, hit0), np.where(use, cp, cp0)))
        return out

    honest = new.sums((deep["rank"] == 1).to_numpy(), deep["played_cp"].to_numpy())
    honest_was = was.sums((old["rank"] == 1).to_numpy(), old["played_cp"].to_numpy())
    enough = (honest[:, 0] >= 10) & (honest[:, 9] >= me.MIN_MOVES) & (honest_was[:, 0] >= 10) & (honest_was[:, 9] >= me.MIN_MOVES)
    usable, all_games = np.flatnonzero(enough), np.arange(len(enough))
    print(f"{len(all_games)} games, {len(usable)} with enough moves for a single-game verdict")

    hit = (deep["rank"] == 1).to_numpy()
    c = new.credit(deep["played_cp"].to_numpy())
    print("\nCheck on honest players: average credit found / expected (rating and position), by rating")
    elo = old["elo"].to_numpy() // 200 * 200
    print("  " + "; ".join(f"{b}: {c[elo == b].mean():.3f}/{new.c2[elo == b].mean():.3f}" for b in np.unique(elo)))
    for name, x in (("rating", new.c1), ("rating and position", new.c2)):
        print(f"  differences in credit between single moves explained by {name}: {1 - ((c - x) ** 2).mean() / c.var():.0%}")
    print(f"  best move, Regan range: found {hit[new.in_regan].mean():.1%}, Regan expects {new.p[new.in_regan].mean():.1%}; evidence range: {hit[new.in_ev].mean():.1%}, {new.q[new.in_ev].mean():.1%}")

    kinds, shares = ("same engine", "other search", "varied moves"), (0.1, 0.25, 0.5, 1.0)
    cases = [(k, s) for k in kinds for s in shares]
    cheats = [play(new, k, s) for k, s in cases]
    low = Search(deep, fold, np.full(n, 1000))
    strong = (old["elo"].is_between(1800, 2199)).to_numpy()
    strong_games = np.unique(old["g"].to_numpy()[strong])
    borrowed = low.sums(hit, deep["played_cp"].to_numpy())

    for size, games, repeats, fprs in ((1, usable, 1, (0.01, 0.001)), (4, all_games, 40, (0.01,)), (10, all_games, 40, (0.01,))):
        for fpr in fprs:
            point, h, cut = caught(new, honest, cheats, games, band, size, repeats, fpr)
            boot = np.array([caught(new, honest, [[x[b % DRAWS]] for x in cheats], rng.choice(games, len(games)), band, size, min(repeats, 6), fpr)[0] for b in range(BOOT)])
            lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
            print(f"\n### {size} game(s) per player, {fpr:.1%} false positives ({len(games)} games{', regrouped 40 times' if size > 1 else ''})")
            print("| Cheater | Share | " + " | ".join(METHODS) + " |\n|---|---:|" + "---:|" * len(METHODS))
            for j, (k, s) in enumerate(cases):
                print(f"| {k} | {s:.0%} | " + " | ".join(f"{point[j, m]:.0%} ({lo[j, m]:.0%}-{hi[j, m]:.0%})" for m in range(len(METHODS))) + " |")
            if fpr == 0.01:
                t = enough_moves(teams(np.intersect1d(games, strong_games), band, size, repeats), honest)
                s = low.scores(borrowed[t].sum(1), low.null[t[:, 0]] if size == 1 else None, h[:, :6])
                print("| none, 1800-2199 player on a 1000 account | | " + " | ".join(f"{x:.0%}" for x in (s > cut).mean(0)) + " |")
                print("Gain in points over move evidence, and over Regan:")
                for j, (k, s) in enumerate(cases):
                    if s in (0.25, 0.5):
                        print(f"  {k}, {s:.0%}: " + "; ".join(
                            f"{METHODS[m]} - {METHODS[r]} {100 * (point[j, m] - point[j, r]):+.0f} ({100 * np.percentile(boot[:, j, m] - boot[:, j, r], 2.5):+.0f} to {100 * np.percentile(boot[:, j, m] - boot[:, j, r], 97.5):+.0f})"
                            for m, r in ((5, 2), (5, 1), (6, 2))))
            if size == 1 and fpr == 0.01:
                print("Honest players flagged, by rating (evidence / Score as it is / Score vs rating and position): " + "; ".join(
                    f"{b}: " + "/".join(f"{(h[band[games] == b][:, m] > cut[m]).mean():.1%}" for m in (2, 3, 5)) + f" of {(band[games] == b).sum()}" for b in np.unique(band[games])))

    print("\n### Did the deeper search help? Cheater follows the deep engine; detector uses the quick or the deep search (1% false positives)")
    print("| Games | Share | Regan quick | Regan deep | evidence quick | evidence deep | Score vs position quick | deep |\n|---:|---:|" + "---:|" * 6)
    for size, games, repeats in ((1, usable, 1), (4, all_games, 40), (10, all_games, 40)):
        some = [play(was, "same engine", s) for s in shares]
        a, b = caught(was, honest_was, some, games, band, size, repeats, 0.01)[0], caught(new, honest, cheats[:4], games, band, size, repeats, 0.01)[0]
        for j, s in enumerate(shares):
            print(f"| {size} | {s:.0%} | " + " | ".join(f"{x[j, m]:.0%}" for m in (1, 2, 5) for x in (a, b)) + " |")


if __name__ == "__main__":
    main()
