"""Did declared bots (computer accounts) distort the hard-moves result for strong players?

    uv run python scripts/analysis/hard_moves_bots.py

Same positions and weights as hard_moves_by_clock.py's report, with and without moves made by accounts titled BOT.
Last part: the accuracy comparison of human_models_by_clock.py on people's moves only.
"""

import json
import re

import numpy as np
import polars as pl

rng = np.random.default_rng(0)
for speed, size in (("rapid", 20000), ("blitz", 10000)):
    text = open(f"data/raw/sample_2025-11_{size}_{speed}.pgn").read()  # noqa: SIM115
    bots = set()
    for g in re.split(r"\n(?=\[Event )", text):
        tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE))
        for side, letter in (("White", "w"), ("Black", "b")):
            if tag.get(f"{side}Title") == "BOT":
                bots |= {(tag.get(k, "-"), letter) for k in ("Site", "GameURL")}
    d = f"data/analysis/hard_moves/{speed}"
    df = pl.read_parquet(f"{d}/only.parquet")
    print(f"\n{speed}: example id {df['game'][0]}, {len(bots)} bot sides")
    for m in ("maia1", "maia2", "otter", "maia3"):
        t = pl.read_parquet(f"{d}/{m}.parquet")
        df = df.with_columns(pl.Series(f"p_{m}", [json.loads(x)[b] for x, b in zip(t[m], df["best"], strict=True)]))  # chance of the only move
    side = df["fen"].str.split(" ").list.get(1).to_list()
    ids = [str(x).rsplit("/", 1)[-1] for x in df["game"]]
    short = {(a.rsplit("/", 1)[-1], b) for a, b in bots}
    df = df.with_columns(bot=pl.Series([(i, s) in short for i, s in zip(ids, side, strict=True)]))
    for name, part in (("all", df), ("2000+", df.filter(pl.col("elo") >= 2000))):
        print(f"  {name}: {part['bot'].sum()} of {len(part)} moves by bots")
        for label, x in (("with bots", part), ("people only", part.filter(~pl.col("bot")))):
            y, w, game = x["found"].to_numpy().astype(float), x["weight"].to_numpy(), x["game"].to_numpy()
            _, code = np.unique(game, return_inverse=True)
            cells = []
            for m in ("maia1", "maia2", "otter", "maia3"):
                e = (y - x[f"p_{m}"].to_numpy()) * w
                num, den = np.bincount(code, e), np.bincount(code, w)
                k = rng.integers(0, len(num), (1000, len(num)))
                lo, hi = np.percentile(num[k].sum(1) / den[k].sum(1), [2.5, 97.5])
                cells.append(f"{m} {100 * e.sum() / w.sum():+.1f} ({100 * lo:+.1f} to {100 * hi:+.1f})")
            print(f"    {label:<12} n={len(x)}: " + ", ".join(cells))

print("\nAccuracy of the models on people's moves only: exact move, log loss, difference from Otter (95%)")
for name, pgn in (("human_models", "sample_2025-10_4000_rapid"), ("human_models_blitz", "sample_2025-11_10000_blitz")):
    bots = set()
    for g in re.split(r"\n(?=\[Event )", open(f"data/raw/{pgn}.pgn").read()):  # noqa: SIM115
        tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE))
        bots |= {(tag["Site"], letter) for side, letter in (("White", "w"), ("Black", "b")) if tag.get(f"{side}Title") == "BOT"}
    df = pl.read_parquet(f"data/analysis/{name}/positions.parquet")
    person = np.array([(g, f.split(" ")[1]) not in bots for g, f in zip(df["game"], df["fen"], strict=True)])
    loss, top = {}, {}
    for m in ("maia1", "maia2", "otter", "maia3"):
        chances = [json.loads(x) for x in pl.read_parquet(f"data/analysis/{name}/{m}.parquet")[m]]
        loss[m] = np.array([-np.log(max(1e-4, c[mv])) for c, mv in zip(chances, df["played"], strict=True)])
        top[m] = np.array([max(c, key=c.get) == mv for c, mv in zip(chances, df["played"], strict=True)])
    for group, sel in (("all people", person), ("people 2000+", person & (df["elo"].to_numpy() >= 2000))):
        _, code = np.unique(df["game"].to_numpy()[sel], return_inverse=True)
        k = rng.integers(0, code.max() + 1, (1000, code.max() + 1))
        print(f"{name}, {group}: {sel.sum()} moves; {(~person).sum()} moves by bots left out in all")
        for m in loss:
            e, n = np.bincount(code, (loss[m] - loss["otter"])[sel]), np.bincount(code)
            lo, hi = np.percentile(e[k].sum(1) / n[k].sum(1), [2.5, 97.5])
            print(f"    {m:<6} {top[m][sel].mean():.1%}  {loss[m][sel].mean():.3f}  {e.sum() / n.sum():+.3f} ({lo:+.3f} to {hi:+.3f})")
