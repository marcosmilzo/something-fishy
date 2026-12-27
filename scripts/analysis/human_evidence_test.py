"""Does move evidence with the human models beat our other scores? ChessFraud, the 32 open players, one game at a time (blitz).

    uv run python scripts/analysis/human_evidence_test.py | tee data/analysis/human_evidence.txt       # needs correction_blitz.py, help_on_off.py

Evidence of a move: fishy.models.human_evidence. Honest chance from Allie as it is, Maia-3 corrected and Maia-3 as it is. A game's score is made in two
ways: added up without order, and read in order (help in runs, fishy.eval.help_series). Nothing is learned from ChessFraud.
Compared on the same games with: credit above expected (nothing learned from cheaters either) and help on or off (learned from ChessFraud's cheaters).
Rated 2400 and up: left out, the detector cannot judge there (docs/DECISIONS.md, 2026-12-27).

Reading, fixed before the run (2026-12-27). Main score: Allie, in order. Main question: AUC against credit above expected, any help and light help (up to
25% of moves). Better = the range of the difference is above zero in at least one, and not below zero in the other. Not better = the piece is not used
as a score of its own (docs/detector-design.md, piece 4). Beating help on or off would be a bonus: it had cheaters to learn from.
Line for "suspicious": 1% of about 1,300 honest Lichess blitz games flagged (blitz.parquet, below 2400; none from ChessFraud); then what share of ChessFraud's
honest and helped games it flags. Ranges: 95%, whole players drawn again 2,000 times.
"""

from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import load as lichess
from correction_blitz import options

from fishy.eval.help_series import read_game
from fishy.models.correction import Correction
from fishy.models.human_evidence import add_up, move_evidence

KEYS, FEWEST, rng = ["game", "player", "ply"], 10, np.random.default_rng(0)
layer = Correction.load(Path("models/correction/blitz_maia3.json"))


def games(d: pl.DataFrame) -> pl.DataFrame:
    d = d.sort(KEYS)
    allie, maia = options(d, "allie"), options(d, "maia3")
    e = {"allie": move_evidence(allie), "maia3_corrected": move_evidence(maia, layer.chances(maia)), "maia3": move_evidence(maia)}
    d = d.select(*KEYS, "elo").with_columns(**{k: pl.Series(v) for k, v in e.items()})
    rows = []
    for (game, player), g in d.group_by(["game", "player"], maintain_order=True):
        if len(g) >= FEWEST:
            x = {k: g[k].to_numpy() for k in e}
            rows.append({"game": game, "player": player, "elo": g["elo"][0], "n": len(g)} | {f"{k}_sum": add_up(v) for k, v in x.items()} | {f"{k}_order": read_game(v)[0] for k, v in x.items()})
    return pl.DataFrame(rows)


honest = games(pl.concat([lichess("fit"), lichess("test")]).filter(pl.col("elo") < 2400))
allie = pl.read_parquet("data/analysis/allie/chessfraud.parquet").with_columns(pl.col("player").cast(pl.String)).select(*KEYS, "allie")
real = pl.read_parquet("data/tables/chessfraud_moves.parquet").filter(pl.col("skipped").is_null(), pl.col("elo") < 2400).join(allie, on=KEYS, how="inner")
other = pl.read_parquet("data/analysis/help_on_off_games.parquet").select("game", "player", "bad", "share", "credit", on_off="in_order")
d = games(real).join(other, on=["game", "player"], how="inner", maintain_order="left")
d.write_parquet("data/analysis/human_evidence_games.parquet")
honest.write_parquet("data/analysis/human_evidence_honest.parquet")
NAMES = {"credit": "Credit above expected", "on_off": "Help on or off (learned from cheaters)", "allie_order": "**Allie, in order**", "allie_sum": "Allie, added up", "maia3_corrected_order": "Maia-3 corrected, in order",
         "maia3_corrected_sum": "Maia-3 corrected, added up", "maia3_order": "Maia-3 as it is, in order"}
print(f"{len(d)} ChessFraud games of {d['player'].n_unique()} players below 2400: {d['bad'].sum()} helped, {(~d['bad']).sum()} honest. {len(honest)} honest Lichess blitz games")
people = d["player"].unique().sort().to_list()
draws = rng.multinomial(len(people), np.ones(len(people)) / len(people), 2000).astype(float)
who = np.array([people.index(p) for p in d["player"]])
bad, share = d["bad"].to_numpy(), d["share"].to_numpy()


def count(v):
    return np.bincount(v, minlength=len(people)).astype(float)


def auc(s, use):
    """AUC on all games, and in every repetition; wins are added up per pair of players first."""
    a, h = use & bad, ~bad
    pair, m = (s[a][:, None] > s[h]) + 0.5 * (s[a][:, None] == s[h]), np.zeros((len(people),) * 2)
    np.add.at(m, (who[a][:, None], who[h][None]), pair)
    return pair.mean(), ((draws @ m) * draws).sum(1) / ((draws @ count(who[a])) * (draws @ count(who[h])))


def said(x, b, digits=0, sign=""):
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return f"{x:{sign}.{digits}f} ({lo:{sign}.{digits}f} to {hi:{sign}.{digits}f})"


for title, lo, hi in (("Any help", 0, 1), ("Help on up to 25% of moves", 0, 0.25), ("25 to 75%", 0.25, 0.75), ("More than 75%", 0.75, 1)):
    use = (share > lo) & (share <= hi)
    r = {k: auc(d[k].to_numpy(), use) for k in NAMES}
    print(f"\n### {title} ({(use & bad).sum()} helped games)\n| Score | AUC (%) | Against credit above expected (points) | Against help on or off |\n|---|---:|---:|---:|")
    for k, name in NAMES.items():
        diff = [said(100 * (r[k][0] - r[b][0]), 100 * (r[k][1] - r[b][1]), 1, "+") if k != b else "" for b in ("credit", "on_off")]
        print(f"| {name} | {said(100 * r[k][0], 100 * r[k][1])} | {diff[0]} | {diff[1]} |")

print("\n### With the line that flags 1% of honest Lichess blitz games\n| Score | Honest ChessFraud games flagged | Helped: any | up to 25% | 25 to 75% | more than 75% |\n|---|---:|---:|---:|---:|---:|")
for k in list(NAMES)[2:]:
    over = d[k].to_numpy() > np.quantile(honest[k], 0.99)
    row = []
    for use in (~bad, bad, bad & (share <= 0.25), bad & (share > 0.25) & (share <= 0.75), bad & (share > 0.75)):
        with np.errstate(invalid="ignore"):
            row.append(said(100 * over[use].mean(), 100 * (draws @ count(who[use & over])) / (draws @ count(who[use]))))
    print(f"| {NAMES[k]} | " + " | ".join(row) + " |")
print("\nIs the line fair to every rating? Honest Lichess games flagged, Allie in order / added up:")
for lo in (800, 1200, 1600, 2000):
    g = honest.filter(pl.col("elo").is_between(lo, lo + 399))
    print(f"  {lo}-{lo + 399}: " + " / ".join(f"{(g[k] > np.quantile(honest[k], 0.99)).mean():.1%}" for k in ("allie_order", "allie_sum")) + f" of {len(g)}; middle score {g['allie_order'].median():+.2f}")
