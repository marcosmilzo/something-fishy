"""How can the dots of the Niemann report be matched to tournaments in Gigabase? A look at the ingredients, before writing the matching.

    uv run python scripts/analysis/peer_events_look.py

1. Which header fields tell classical from rapid, blitz and online? 2. On Niemann's own events: is the dot's date the first or the last day,
and does the dot's area grow with the number of moves?
"""

import re
from collections import Counter
from pathlib import Path

import numpy as np
import polars as pl

games = [dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE)) | {"n": len(re.findall(r"\d+\.(?!\.)", g.split("]\n\n")[-1]))}
         for f in sorted(Path("data/raw/manual").glob("peers_*.pgn")) for g in re.split(r"\n\n(?=\[Event )", f.read_text(errors="replace"))]
print(len(games), "games; fields:", Counter(k for g in games for k in g).most_common(40))
for k in ("EventType", "TimeControl", "EventCategory", "SourceTitle", "Source"):
    print(k, Counter(g.get(k, "-")[:40] for g in games).most_common(12))
g = pl.DataFrame([{k: x.get(k) for k in ("Event", "Date", "White", "Black", "n")} for x in games])
fir = g.filter(pl.col("White").str.contains("Firouzja") | pl.col("Black").str.contains("Firouzja"))
with pl.Config(tbl_rows=60, fmt_str_lengths=60):
    print(fir.group_by("Event").agg(pl.len(), a=pl.col("Date").min(), b=pl.col("Date").max()).sort("a").filter(pl.col("a") < "2019").head(60))

pos = pl.read_parquet("data/analysis/detectors/human/positions.parquet").group_by("event").agg(moves=pl.len(), games=pl.col("game").n_unique())
dates = {}
for t in re.split(r"\n\n(?=\[)", Path("data/raw/niemann_report_events.pgn").read_text()):
    h = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', t, re.MULTILINE))
    if "ReportEvent" in h:
        dates.setdefault(h["ReportEvent"], []).append(h["Date"])
t = pl.read_csv("data/analysis/niemann/events.csv").join(pos, on="event").with_columns(
    first=pl.col("event").replace_strict({k: min(v) for k, v in dates.items()}, default=None).str.to_date("%Y.%m.%d", strict=False),
    last=pl.col("event").replace_strict({k: max(v) for k, v in dates.items()}, default=None).str.to_date("%Y.%m.%d", strict=False),
    table=pl.col("date").str.to_date("%Y.%m.%d", strict=False))
dots = pl.read_csv("data/analysis/niemann/peer_scores.csv", try_parse_dates=True).filter(player="Niemann")
rows = []
for when, s, area in dots.select("date", "score", "area").iter_rows():
    k = t.filter((pl.col("event_strength") - s).abs() < 0.05, (pl.col("table") - pl.lit(when)).dt.total_days().abs() < 20)
    if len(k) == 1 and k["first"][0] and k["last"][0]:  # incomplete dates are skipped
        r = k.row(0, named=True)
        rows.append((r["event"], (when - r["table"]).days, (when - r["first"]).days, (when - r["last"]).days, area, r["moves"]))
m = pl.DataFrame(rows, schema=["event", "from_table", "from_first", "from_last", "area", "moves"], orient="row")
with pl.Config(tbl_rows=60):
    print(m.sort("area"))
for c in ("from_table", "from_first", "from_last"):
    print(c, np.percentile(m[c], [0, 10, 50, 90, 100]))
print("area per counted move", np.percentile(m["area"] / m["moves"], [0, 10, 50, 90, 100]).round(2), "correlation", np.corrcoef(m["area"], m["moves"])[0, 1].round(3))
