"""How well do our versions of Regan's method and of per-move evidence (ChessForensics' idea) work?

    uv run python scripts/analysis/detector_positions.py online     # and: masters, niemann
    uv run python scripts/analysis/detectors_test.py online         # honest rapid players; help inserted artificially
    uv run python scripts/analysis/detectors_test.py niemann        # masters as honest group, then his 74 events
    uv run python scripts/analysis/detectors_test.py niemann --deep # the same with the 300,000-node values of deep_values_pass.py

online: models are fitted on 60% of the players and tested on the other 40%. Thresholds come from honest test players, at a
1% false positive rate (0.1% would need several times more players). Help = a share of moves replaced by the engine's first
choice, so the engine is the same one the detector uses: optimistic. "Borrowed strength" uses no engine at all: real games of
1800-2199 players scored as if the account were rated 1000, the case of a chat assistant that plays like a good human.
"""

import argparse
import re

import numpy as np
import polars as pl

from fishy.baselines.move_evidence import MoveEvidence
from fishy.baselines.regan import ReganModel, counted, fit_sc, prepare

D = "data/analysis/detectors"
SAMPLE = "data/raw/sample_2025-11_20000_rapid.pgn"
rng = np.random.default_rng(0)


def load(name: str) -> pl.DataFrame:
    """The set without computers: they had slipped into the honest groups (TCEC engine games, declared bots on Lichess)."""
    df = pl.read_parquet(f"{D}/{name}.parquet")
    bots = set()
    if name == "online":
        tags = re.findall(r'^\[(White|Black)(Title)? "([^"]*)"\]', open(SAMPLE).read(), re.MULTILINE)  # noqa: SIM115
        names = {}
        for side, title, value in tags:
            if not title:
                names[side] = value
            elif value == "BOT":
                bots.add(names[side])
    clean = df.filter((pl.col("elo").is_null() | (pl.col("elo") < 2900)) & ~pl.col("player").is_in(list(bots)))
    print(f"{name}: removed {df['game'].n_unique() - clean['game'].n_unique()} games by computers, {clean['game'].n_unique()} left")
    return clean


def helped(df: pl.DataFrame, share: float) -> pl.DataFrame:
    """Replace this share of the moves by the engine's first choice."""
    use = pl.Series(rng.random(len(df)) < share)
    return df.with_columns(rank=pl.when(use).then(1).otherwise("rank"), played_cp=pl.when(use).then(pl.col("values").list.first()).otherwise("played_cp"))


def team(df: pl.DataFrame, size: int, repeats: int = 1) -> pl.DataFrame:
    """Made-up players with ``size`` games each: random games of different players from the same 200-point band."""
    games = df.group_by("game", maintain_order=True).agg(pl.col("elo").first() // 200)
    out = []
    for rep in range(repeats):
        for (band,), g in games.group_by(["elo"], maintain_order=True):
            ids = rng.permutation(g["game"].to_numpy())
            n = len(ids) // size
            if n == 0:
                continue
            out.append(pl.DataFrame({"game": ids[: n * size], "unit": [f"{band}-{rep}-{k // size}" for k in range(n * size)]}))
    return df.join(pl.concat(out), on="game", how="inner")


def scores(regan, ev, df, by):
    a = regan.score(df, by, min_moves=8).select(*by, "z", "z_mm", "z_asd")
    b = ev.score(df, by)
    b = b.select(*by, "db", "db_calibrated")
    return a.join(b, on=by, how="inner")


METHODS = {"z_mm": "best-move rate only", "z": "Regan (rate + loss)", "db_calibrated": "per-move evidence"}


def online() -> None:
    df = load("online")
    players = df["player"].unique().sort().to_numpy()
    train = set(rng.permutation(players)[: int(0.6 * len(players))])
    is_train = pl.col("player").is_in(list(train))
    fit, test = df.filter(is_train), df.filter(~is_train)
    regan, ev = ReganModel.fit(fit), MoveEvidence.fit(fit)
    print(f"{fit['player'].n_unique()} players to fit, {test['player'].n_unique()} to test (one game each), {len(df)} decisions\n")
    print("Regan's parameters by rating (s smaller = finer judgement):")
    for b in regan.bands:
        print(f"  {b['band']}-{b['band'] + 199}: s {b['s']:.3f}  c {b['c']:.3f}  best move {b['mm']:.1%}  n={b['n']}")
    print(f"  spread of honest single games: best-move z {regan.sigma[0]:.2f}, loss z {regan.sigma[1]:.2f} (Regan allows 1.15 and 1.4)")
    p = ev.match_probability(test.filter(pl.col("values").list.first().abs() <= 600))
    hit = (test.filter(pl.col("values").list.first().abs() <= 600)["rank"] == 1).to_numpy()
    order = p.argsort().argsort()
    auc = (order[hit].mean() - (hit.sum() - 1) / 2) / (~hit).sum()
    print(f"\nPer-move evidence, honest test moves: AUC {auc:.3f} (the paper reports about 0.75); by predicted chance:")
    for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)):
        k = (p >= lo) & (p < hi)
        print(f"  {lo:.0%}-{min(hi, 1):.0%}: predicted {p[k].mean():.1%}, found {hit[k].mean():.1%} (n={k.sum()})")

    for size, repeats in ((1, 1), (4, 4), (10, 10)):
        units = team(test, size, repeats)
        honest = scores(regan, ev, units, ["unit"])
        col = {m: ("db" if m == "db_calibrated" and size > 1 else m) for m in METHODS}
        cut = {m: np.quantile(honest[c], 0.99) for m, c in col.items()}
        print(f"\n### {size} game(s) per player: caught at 1% false positives ({len(honest)} honest units{', games reused between units' if repeats > 1 else ''})")
        print("| Engine moves | " + " | ".join(METHODS.values()) + " |\n|---|" + "---:|" * len(METHODS))
        for share in (0.1, 0.25, 0.5, 1.0):
            s = scores(regan, ev, helped(units, share), ["unit"])
            print(f"| {share:.0%} | " + " | ".join(f"{(s[c] > cut[m]).mean():.0%}" for m, c in col.items()) + " |")
        strong = units.filter(pl.col("elo").is_between(1800, 2199)).with_columns(elo=pl.lit(1000))
        s = scores(regan, ev, strong, ["unit"])
        low = honest.join(units.filter(pl.col("elo").is_between(800, 1199)).select("unit").unique(), on="unit")
        print(f"| none, but plays like 1800-2199 on a 1000 account (n={len(s)}) | "
              + " | ".join(f"{(s[c] > max(cut[m], np.quantile(low[c], 0.99))).mean():.0%}" for m, c in col.items()) + " |")
        if size == 1:
            fpr = honest.with_columns(band=pl.col("unit").str.split("-").list.first().cast(pl.Int64) * 200)
            print("False positives by rating, single game: " + "; ".join(
                f"{b}: " + "/".join(f"{(g[c] > cut[m]).mean():.1%}" for m, c in col.items()) for (b,), g in fpr.sort("band").group_by(["band"], maintain_order=True)))


def niemann(deep: bool = False) -> None:
    masters, hans = load("masters"), load("niemann")
    if deep:
        from detectors_real import add_deep

        quick = {"masters": masters, "niemann": hans}
        masters, hans = add_deep(masters, "masters"), add_deep(hans, "niemann")
        for name, d in (("masters", masters), ("niemann", hans)):
            print(f"{name}, 300,000 nodes: {len(d)} decisions (quick search {len(quick[name])}), best move played {(d['rank'] == 1).mean():.1%} (quick {(quick[name]['rank'] == 1).mean():.1%})")
    # some broadcasts give no ratings: take the one from his nearest rated game
    known = hans.filter(pl.col("elo").is_not_null()).select(pl.col("date").str.to_date("%Y.%m.%d"), "elo").unique().sort("date")
    missing = hans.filter(pl.col("elo").is_null())["game"].n_unique()
    hans = (hans.with_columns(day=pl.col("date").str.to_date("%Y.%m.%d")).sort("day")
            .join_asof(known.rename({"date": "day", "elo": "near"}), on="day", strategy="nearest").with_columns(elo=pl.coalesce("elo", "near")).drop("near", "day"))
    print(f"Rating filled in for {missing} of his games")
    regan, ev = ReganModel.fit(masters, width=100), MoveEvidence.fit(masters, width=100)
    print(f"Honest group: {masters['game'].n_unique()} classical player-games of masters. His: {hans['game'].n_unique()} games, {hans['event'].n_unique()} events, {len(hans)} decisions")
    for b in regan.bands:
        print(f"  {b['band']}: s {b['s']:.3f}  c {b['c']:.3f}  best move {b['mm']:.1%}  n={b['n']}")
    print(f"  spread of honest single games: {regan.sigma[0]:.2f} and {regan.sigma[1]:.2f}")
    r = regan.score(hans, ["event", "date"], min_moves=60, ipr=True)
    e = ev.score(hans, ["event", "date"]).select("event", "date", "db")
    report = pl.read_csv(f"{D.replace('detectors', 'niemann')}/events.csv").select("event", "t1", "event_strength", "overperformance")
    t = r.join(e, on=["event", "date"]).join(report, on="event").sort("date")
    roi = {}
    for line in open("data/external/regan_niemann/NiemannROI.txt"):  # noqa: SIM115
        if m := re.match(r"\s*\d+\s+([\d.]+)%\s+[\d.]+\s+([\d.]+)\s.*\d{4}\s+(\S+)_SF11", line):
            roi[m[3]] = (float(m[1]), float(m[2]))
    from strength_vs_regan import PAIRS

    match = [next((roi[f] for k, v in PAIRS.items() if ev_.startswith(k) for f in roi if f.startswith(v)), (None, None)) for ev_ in t["event"]]
    t = t.with_columns(his_match=pl.Series([m[0] for m in match], dtype=pl.Float64), his_roi=pl.Series([m[1] for m in match], dtype=pl.Float64))
    t.write_parquet(f"{D}/niemann_events_{'deep' if deep else 'quick'}.parquet")
    print("\n| Event | Moves | Our match | Chess.com T1 | Regan match | Our index | Regan's index | Strength Score | Evidence (dB) |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for x in t.iter_rows(named=True):
        print(f"| {x['event']} | {x['moves']} | {x['mm']:.1%} | {x['t1']:.1f}% | {x['his_match'] or 0:.1f}% | {x['index']:.1f} | {x['his_roi'] or 0:.1f} | {x['event_strength']} | {x['db']:+.1f} |")

    def corr(a, b, label):
        k = t.select(a, b).drop_nulls().to_numpy()
        boot = [np.corrcoef(k[i].T)[0, 1] for i in rng.integers(0, len(k), (4000, len(k)))]
        print(f"  {label:<52} {np.corrcoef(k.T)[0, 1]:+.2f} (95% {np.percentile(boot, 2.5):+.2f} to {np.percentile(boot, 97.5):+.2f}, n={len(k)})")

    print("\nDo we reproduce others' numbers? Correlation over events:")
    corr("mm", "his_match", "our match rate, Regan's match rate")
    corr("mm", "t1", "our match rate, Chess.com's T1")
    corr("index", "his_roi", "our Regan index, Regan's own index")
    corr("index", "overperformance", "our Regan index, Chess.com overperformance")
    corr("db", "his_roi", "per-move evidence, Regan's own index")
    corr("db", "overperformance", "per-move evidence, Chess.com overperformance")
    all_r, all_e = regan.score(hans.with_columns(all=pl.lit(1)), ["all"], ipr=True), ev.score(hans.with_columns(all=pl.lit(1)), ["all"])
    print(f"\nAll his games together: index {all_r['index'][0]:.1f} (z {all_r['z'][0]:+.2f}), IPR {all_r['ipr'][0]:.0f} at average rating {all_r['elo'][0]:.0f}, evidence {all_e['db'][0]:+.1f} dB")
    # what honest masters get when the model has never seen them: two halves of the players, each scored by the other half's model
    who = rng.permutation(masters["player"].unique().sort().to_numpy())
    halves = [set(who[: len(who) // 2]), set(who[len(who) // 2 :])]
    for n in (1, 9):
        rs, es = [], []
        for k in (0, 1):
            seen, new = (masters.filter(pl.col("player").is_in(list(halves[j]))) for j in (1 - k, k))
            units = team(new, n, 1 if n == 1 else 6)
            rs.append(ReganModel.fit(seen, width=100).score(units, ["unit"]))
            es.append(MoveEvidence.fit(seen, width=100).score(units, ["unit"]))
        i, e = pl.concat(rs)["index"], pl.concat(es)["db"]
        print(f"Unseen honest masters, {n} game(s) each{', games reused' if n > 1 else ''} (n={len(i)}): index mean {i.mean():.1f}, sd {i.std():.1f}, 99% below {np.quantile(i, 0.99):.1f}; "
              f"evidence median {e.median():+.1f}, 99% below {np.quantile(e, 0.99):+.1f} dB")
        if n == 9:  # his events against that line; how rare each is among the unseen honest masters
            for col, honest in (("index", i.to_numpy()), ("db", e.to_numpy())):
                top = t.sort(col, descending=True).head(3)
                print(f"  {col}: {(t[col] > np.quantile(honest, 0.99)).sum()} of {len(t)} events above the 1% line {np.quantile(honest, 0.99):.2f} (about {len(t) * 0.01:.1f} expected by luck); highest: "
                      + "; ".join(f"{x['event']} {x[col]:.2f}, reached by {(honest >= x[col]).mean():.1%} of honest units" for x in top.iter_rows(named=True)))
    s, c = fit_sc(prepare(counted(hans)))
    print(f"His own s {s:.3f}, c {c:.3f}; expected at his average rating {tuple(round(float(v), 3) for v in regan.skill(all_r['elo'][0]))}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", choices=("online", "niemann"))
    ap.add_argument("--deep", action="store_true", help="niemann only: values from the 300,000-node search")
    a = ap.parse_args()
    if a.deep and a.which != "niemann":
        ap.error("--deep is for niemann; the online set has strength_score_detector.py")
    niemann(a.deep) if a.which == "niemann" else online()
