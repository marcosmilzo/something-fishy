"""One score per player: does it work, does the order of moves stay in, does thinking time stay in? docs/player-score.md has the reading, fixed before the run.

    uv run python scripts/analysis/player_score_test.py | tee data/analysis/player_score/test.txt

A  Pilot: 28 honest Lichess players, 100 dated blitz games each. In the last N games a share of the moves is replaced by one of the engine's moves that costs at
   most 3 points, picked as a person would (helper "person" of dated_pilot_evidence.py); at random moments, or in runs (helped again with chance 0.8).
   "Without order" = help at random moments assumed. Made-up help says nothing about thinking time, so time is judged here on honest games only.
   The person picks with Allie's chances, as in the earlier test, so Allie knows this helper a little too well; Maia-3 does not.
B  ChessFraud, open players: real help, real thinking time. One game, and accounts of 3 games of one player (40 draws each), all helped or all honest.
   What time looks like with help is learned on the other three groups of players. Honest thinking time always comes from Lichess.
Line: 1% of made-up honest accounts of the same length, from single games of other Lichess players, each game from the 80 nearest in rating.
Added after the run, as a side number: the same at a 0.1% line, which rests on a handful of made-up accounts and is therefore rough.
Ranges: 95%, whole players drawn again 4,000 times. Moves: positions not yet decided. Time: from move 9 on, whole seconds.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl
from dated_pilot_evidence import KEYS, NEAR, D, P, pilot

from fishy.models.correction import Options, blitz_chances, win
from fishy.models.human_evidence import evidence_of_all
from fishy.models.player_score import TimeModel, account_score, game_scores, slope_parts

rng, MODELS = np.random.default_rng(0), ("allie", "maia3")
SECONDS = np.r_[np.arange(16), 16 * np.exp(np.arange(47) / 7.06)]  # what Allie's 63 time steps stand for
NEAREST, MADE_UP, DRAWS, STAY = 80, 300, 10, 0.8
OUT = Path("data/analysis/player_score")


def expected_time(bins):
    p = np.maximum(np.array(bins.to_list()), 1e-9)
    return p @ np.log(SECONDS + 0.5) / p.sum(1)


def evidence(d, model, five=False):
    """Evidence of the move played; with ``five`` also of the engine's five, and the model's chance of those."""
    clock = "clock" if "clock" in d.columns else "clock_before"
    o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d[clock].to_numpy(), d["played"].to_list())
    chance = blitz_chances(o, model)
    e = evidence_of_all(o, chance)
    if not five:
        return e[o.played]
    out, ends = np.full((len(d), 11), np.nan), np.r_[o.start[1:], len(o.moves)]
    out[:, 0] = e[o.played]
    for i, best in enumerate(d["moves"].to_list()):
        at = {m: k for k, m in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
        out[i, 1 : 1 + len(best)] = [e[at[m]] for m in best]
        out[i, 6 : 6 + len(best)] = [chance[at[m]] for m in best]
    return out


class Games:
    """Games of a set, sorted; moves point to them."""

    def __init__(self, d):
        self.table = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first())
        self.n, self.elo, self.who = len(self.table), self.table["elo"].to_numpy(), self.table["player"].to_numpy()
        self.number = {k: i for i, k in enumerate(self.table.select("player", "game").iter_rows())}

    def of(self, d):
        return np.array([self.number.get(k, -1) for k in d.select("player", "game").iter_rows()], int)

    def time(self, d):
        """d: player, game, t (seconds used), think_bins. Slope parts per game."""
        i = self.of(d)
        d, i = d.filter(pl.Series(i >= 0)), i[i >= 0]
        return slope_parts(expected_time(d["think_bins"]), np.log(d["t"].to_numpy() + 0.5), i, self.n)


def lichess():
    """Other honest Lichess players, one game each."""
    moves, times = [], []
    for name in ("blitz", "strong"):
        d = pl.read_parquet(f"{D}/{name}.parquet").with_columns(maia3=pl.read_parquet(f"{D}/human/{name}_maia3.parquet")["maia3"])
        n = len(d)
        d = d.join(pl.read_parquet(f"data/analysis/allie/{name}.parquet").select(*KEYS, "allie", "think_bins"), on=KEYS, how="inner")
        d = d.join(pl.read_parquet(f"{D}/{name}_values_300000.parquet").unique(["fen", "played"]), on=["fen", "played"], how="inner")
        assert len(d) == n
        added = pl.col("event").str.split("+").list.last().cast(pl.Float64)
        times.append(d.filter(pl.col("ply") >= 16, pl.col("clock_before") + added >= pl.col("clock_after")).select("player", "game", "think_bins", t=pl.col("clock_before") - pl.col("clock_after") + added))
        moves.append(d.filter(pl.col("values").list.first().abs() <= 600).select(*KEYS, "elo", "clock_before", "played", "moves", "values", *MODELS))
    d = pl.concat(moves).sort("player", "game", "ply")
    g = Games(d)
    return g, {m: (evidence(d, m), g.of(d)) for m in MODELS}, g.time(pl.concat(times))


def pilot_games():
    d = pilot()
    g = Games(d)
    a = pl.concat([pl.read_parquet(f) for f in sorted((P / "allie").glob("part_*.parquet"))])
    maia = pl.concat([pl.read_parquet(f, columns=[*KEYS, "maia3"]) for f in sorted((P / "maia3").glob("part_*.parquet"))])
    used = []
    for r in pl.read_parquet(P / "games.parquet").select("game", "tc", "side", "clocks").iter_rows():
        base, added = (float(v) for v in r[1].split("+"))
        c = r[3]
        used += [(r[0], k, (c[k - 2] if k >= 2 else base) - c[k] + added) for k in range(r[2], len(c), 2) if c[k] is not None and (k < 2 or c[k - 2] is not None)]
    t = pl.DataFrame(used, schema=["game", "ply", "t"], orient="row")
    t = a.select(*KEYS, "think_bins").join(t, on=["game", "ply"], how="inner").filter(pl.col("ply") >= 16, pl.col("t") >= 0).sort(KEYS)
    n = len(d)
    d = d.join(a.select(*KEYS, "allie"), on=KEYS, how="inner", maintain_order="left").join(maia, on=KEYS, how="inner", maintain_order="left")
    assert len(d) == n
    return d, g, g.time(t)


def chessfraud():
    allie = pl.read_parquet("data/analysis/allie/chessfraud.parquet").with_columns(pl.col("player").cast(pl.String)).select(*KEYS, "allie", "think_bins")
    label = pl.read_parquet("data/analysis/help_on_off_games.parquet").select("game", "player", "bad", "share")
    d = pl.read_parquet("data/tables/chessfraud_moves.parquet").filter(pl.col("skipped").is_null()).join(allie, on=KEYS, how="inner").join(label, on=["game", "player"], how="semi")
    d = d.sort("player", "game", "ply").filter(pl.len().over("player", "game") >= 10)
    t = pl.read_parquet("data/analysis/think_time_moves.parquet").select(*KEYS, "t").join(allie.select(*KEYS, "think_bins"), on=KEYS, how="inner").sort(KEYS)
    g = Games(d)
    truth = g.table.join(label, on=["game", "player"], how="left", maintain_order="left")
    return g, {m: (evidence(d, m), g.of(d)) for m in MODELS}, g.time(t), truth["bad"].to_numpy(), truth["share"].to_numpy()


def near(pool_elo, ratings, accounts):
    """Made-up honest accounts: for every wanted rating a game of one of the 80 nearest. (accounts, games)"""
    close = np.argsort(np.abs(pool_elo[None] - ratings[:, None]), 1, kind="stable")[:, :NEAREST]
    return close[np.arange(len(ratings)), rng.integers(0, NEAREST, (accounts, len(ratings)))]


def said(v, sign=""):
    lo, hi = np.percentile(100 * v[rng.integers(0, len(v), (4000, len(v)))].mean(1), [2.5, 97.5])
    return f"{100 * v.mean():{sign}.0f} ({lo:{sign}.0f} to {hi:{sign}.0f})"


def main():
    OUT.mkdir(exist_ok=True)
    pool, pool_e, pool_t = lichess()
    cf, cf_e, cf_t, bad, share = chessfraud()
    group = {str(q): i for i, h in enumerate(json.loads(Path("configs/chessfraud_rotation.json").read_text())["groups"]) for q in h}
    grp = np.array([group[p] for p in cf.who])

    def weaker(rows):
        a, b = cf_t[:, rows & ~bad].sum(1), cf_t[:, rows & bad].sum(1)
        return max(a[0] / a[1] - b[0] / b[1], 0.0)

    clock = TimeModel.fit(pool_t, weaker(np.ones(cf.n, bool)))
    h = cf_t[:, ~bad].sum(1)
    print(f"Thinking time follows Allie's expected time with slope {clock.honest:.2f} (Lichess, honest), {h[0] / h[1]:.2f} (ChessFraud, honest), lower by {clock.weaker:.2f} with help; "
          f"honest players and games differ by {np.sqrt(clock.spread):.2f}")
    S = {(m, o): game_scores(*pool_e[m], pool.n, o) for m in MODELS for o in (True, False)}

    d, g, t = pilot_games()
    players = list(dict.fromkeys(g.who))
    index = [np.flatnonzero(g.who == p) for p in players]
    gid, open_ = g.of(d), d["values"].list.first().abs().to_numpy() <= 600
    table = {m: evidence(d, m, True) for m in MODELS}
    values = win(np.array([list(v) + [np.nan] * (5 - len(v)) for v in d["values"]], float))
    allowed = np.nan_to_num(np.nanmax(values, 1, keepdims=True) - values, nan=99) <= NEAR
    weight = np.cumsum(np.where(allowed, np.nan_to_num(table["allie"][:, 6:]) + 1e-9, 0), 1)
    weight /= weight[:, -1:]
    age, first = np.concatenate([np.arange(len(i))[::-1] for i in index])[gid], np.r_[True, gid[1:] != gid[:-1]]
    line, lined, strict = {}, {}, {}
    for m in MODELS:
        for o in (True, False):
            made, extra = [], []
            for i in index:
                pick = near(pool.elo, g.elo[i], MADE_UP)
                made.append(account_score(S[m, o][:, pick]))
                extra.append(clock.score(pool_t[:, pick].sum(-1)))
            line[m, o], strict[m, o] = np.quantile(np.concatenate(made), [0.99, 0.999])
            lined[m, o] = np.quantile(np.concatenate(made) + np.concatenate(extra), 0.99)

    def per_account(e, o):
        s = game_scores(np.where(open_, e, 0.0), gid, g.n, o)
        return np.array([account_score(s[:, None, i])[0] for i in index])

    print(f"\n## A. Pilot: {len(players)} honest players, {g.n} games\nAbove the 1% line in their real games (0.3 expected by luck):")
    alarms, time_part = {}, np.array([clock.score(t[:, i].sum(1)) for i in index])
    saved = {"player": players}
    for m in MODELS:
        for o in (True, False):
            s = per_account(table[m][:, 0], o)
            alarms[m, o], alarms[m, o, "time"] = (s > line[m, o]).sum(), (s + time_part > lined[m, o]).sum()
            saved[f"{m}_{'order' if o else 'plain'}"] = s
            print(f"  {m}, {'in order' if o else 'without order'}: {alarms[m, o]}; with thinking time {alarms[m, o, 'time']}")
    print(f"  thinking time alone, evidence per player: from {time_part.min():+.1f} to {time_part.max():+.1f}, middle {np.median(time_part):+.1f}")
    pl.DataFrame(saved | {"time": time_part}).write_parquet(OUT / "pilot_honest.parquet")

    noticed, rare = {}, []
    print("\nPlayers noticed (%)\n| Help | Moves helped | Games | Allie, in order | Allie, without order | difference | Maia-3, in order | Maia-3, without order | difference |\n|---|---:|---:|" + "---:|" * 6)
    for runs in (False, True):
        for part, games in ((0.10, 50), (0.25, 20), (0.50, 10)):
            seen = {(m, o): np.zeros(len(index)) for m in MODELS for o in (True, False)}
            seen_strict = dict.fromkeys(seen, 0.0)
            for _ in range(DRAWS):
                r, use = rng.random(len(d)), np.zeros(len(d), bool)
                if runs:
                    begin, on = part * (1 - STAY) / (1 - part), False
                    for j in range(len(d)):
                        on = r[j] < (part if first[j] else STAY if on else begin)
                        use[j] = on
                else:
                    use = r < part
                pick = np.where(use & (age < games), (rng.random(len(d))[:, None] > weight).sum(1) + 1, 0)
                for k in seen:
                    s = per_account(table[k[0]][np.arange(len(d)), pick], k[1])
                    seen[k] += (s > line[k]) / DRAWS
                    seen_strict[k] += (s > strict[k]).mean() / DRAWS
            noticed[runs, part] = seen
            rare.append(f"| {'in runs' if runs else 'at random'} | {part:.0%} | {games} | " + " | ".join(f"{100 * v:.0f}" for v in seen_strict.values()) + " |")
            cells = [c for m in MODELS for c in (said(seen[m, True]), said(seen[m, False]), said(seen[m, True] - seen[m, False], "+"))]
            print(f"| {'in runs' if runs else 'at random'} | {part:.0%} | {games} | " + " | ".join(cells) + " |", flush=True)

    print("\nThe same at a 0.1% line (rough)\n| Help | Moves helped | Games | " + " | ".join(f"{m}, {'in order' if o else 'without order'}" for m, o in strict) + " |\n|---|---:|---:|---:|---:|---:|---:|")
    print("\n".join(rare))
    print("Honest players above it in their real games: " + ", ".join(f"{(saved[f'{m}_' + ('order' if o else 'plain')] > v).sum()}" for (m, o), v in strict.items()))

    print(f"\n## B. ChessFraud: {bad.sum()} helped and {(~bad).sum()} honest games of {len(set(cf.who))} players")
    people = [np.flatnonzero(cf.who == p) for p in dict.fromkeys(cf.who)]
    clocks = [TimeModel.fit(pool_t, weaker(grp != k)) for k in range(4)]
    print("slope lower with help, learned without each group: " + ", ".join(f"{c.weaker:.2f}" for c in clocks))
    C = {(m, o): game_scores(*cf_e[m], cf.n, o) for m in MODELS for o in (True, False)}
    draw, gains = rng.integers(0, len(people), (4000, len(people))), {}
    for size, light in ((1, 1.0), (1, 0.25), (3, 1.0)):
        accounts, kind, owner = [], [], []
        for j, rows in enumerate(people):
            for b in (False, True):
                mine = rows[(bad[rows] == b) & (share[rows] <= light)]
                if len(mine) >= size:
                    picks = mine[:, None] if size == 1 else np.stack([rng.permutation(mine)[:size] for _ in range(40)])
                    accounts.append(np.sort(picks, 1))
                    kind += [b] * len(picks)
                    owner += [j] * len(picks)
        accounts, kind, owner = np.concatenate(accounts), np.array(kind), np.array(owner)
        clock_part = np.array([clocks[grp[a[0]]].score(cf_t[:, a].sum(1)) for a in accounts])
        # made-up honest accounts of the same length and rating
        ratings = cf.elo[accounts[rng.integers(0, len(accounts), 6000), 0]]
        made = np.argsort(np.abs(pool.elo[None] - ratings[:, None]), 1, kind="stable")[:, :NEAREST][np.arange(6000)[:, None], rng.integers(0, NEAREST, (6000, size))]
        names, cells = {}, {}
        for m in MODELS:
            for o in (True, False):
                s, base = account_score(C[m, o][:, accounts]), account_score(S[m, o][:, made])
                names[m, o, False] = (s, np.quantile(base, 0.99))
                names[m, o, True] = (s + clock_part, np.quantile(base + clock.score(pool_t[:, made].sum(-1)), 0.99))
        names["time", True, True] = (clock_part, np.quantile(clock.score(pool_t[:, made].sum(-1)), 0.99))
        weights = np.array([[1 / max(((owner == j) & (kind == b)).sum(), 1) if size > 1 else 1.0 for j in range(len(people))] for b in (False, True)])
        for k, (s, cut) in names.items():
            wins = np.zeros((len(people), len(people)))  # helped player, honest player
            np.add.at(wins, (owner[kind][:, None], owner[~kind][None]), (s[kind][:, None] > s[~kind]) + 0.5 * (s[kind][:, None] == s[~kind]))
            wins *= weights[1][:, None] * weights[0][None]
            total = np.outer(np.bincount(owner[kind], minlength=len(people)) * weights[1], np.bincount(owner[~kind], minlength=len(people)) * weights[0])
            times = np.array([np.bincount(q, minlength=len(people)) for q in draw]).astype(float)
            auc = 100 * wins.sum() / total.sum(), 100 * ((times @ wins) * times).sum(1) / ((times @ total) * times).sum(1)
            cells[k] = auc, 100 * (s[kind] > cut).mean(), 100 * (s[~kind] > cut).mean()
        title = "One game" if size == 1 else f"Accounts of {size} games"
        print(f"\n### {title}{', help on up to 25% of moves' if light < 1 else ''} ({len(set(owner[kind]))} players with help, {len(set(owner[~kind]))} honest)\n| Score | AUC (%) | Gain from time | Helped above the line | Honest above the line |\n|---|---:|---:|---:|---:|")
        for k, (auc, hit, false) in cells.items():
            text = f"{k[0]}, {'in order' if k[1] else 'without order'}{' + time' if k[2] else ''}" if k[0] != "time" else "time alone"
            gain = ""
            if k[2] and k[0] != "time":
                b = cells[k[0], k[1], False][0]
                r = np.percentile(auc[1] - b[1], [2.5, 97.5])
                gains[size, light, k[0], k[1]] = r[0]
                gain = f"{auc[0] - b[0]:+.1f} ({r[0]:+.1f} to {r[1]:+.1f})"
            r = np.percentile(auc[1], [2.5, 97.5])
            print(f"| {text} | {auc[0]:.0f} ({r[0]:.0f} to {r[1]:.0f}) | {gain} | {hit:.0f}% | {false:.0f}% |")

    print("\n## Reading")
    for m in MODELS:
        seen = 100 * noticed[False, 0.25][m, True].mean()
        print(f"1. {m}: {alarms[m, True]} of 28 honest above the line (at most 1), a quarter of the moves over 20 games noticed {seen:.0f}% (at least 80): {'met' if alarms[m, True] <= 1 and seen >= 80 else 'NOT met'}")
    for m in MODELS:
        worse = []
        for part in (0.10, 0.25):
            diff = noticed[False, part][m, True] - noticed[False, part][m, False]
            worse.append(np.percentile(diff[rng.integers(0, 28, (4000, 28))].mean(1), 97.5) < 0)
        print(f"2. {m}: order {'does harm, out' if any(worse) else 'stays'}")
    ok = gains[3, 1.0, "allie", True] > 0 and alarms["allie", True, "time"] <= 1
    print(f"3. thinking time {'stays' if ok else 'goes out'} (gain with 3 games, lower end {gains[3, 1.0, 'allie', True]:+.1f}; honest above the line with it: {alarms['allie', True, 'time']})")


if __name__ == "__main__":
    main()
