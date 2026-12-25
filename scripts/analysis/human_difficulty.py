"""How likely would a player of his rating find each move? Maia-1 and Otter; Maia-2 has its own script and environment.

    uv run python scripts/analysis/human_difficulty.py                 # positions + Maia-1 + Otter
    uv run --script scripts/analysis/maia2_predict.py data/analysis/detectors/human/positions.parquet data/analysis/detectors/human/maia2.parquet rapid

Positions: Niemann's decisions in data/analysis/detectors/niemann.parquet. None of the three models was trained on classical games,
and Maia-1 stops at 1900. Most games have no clock times, so Otter gets the same made-up clock for every move (900+10, half left).
Missing ratings: his from his nearest rated game, opponents' from the event's average in the Chess.com report.
"""

import json
import time
from pathlib import Path

import chess
import chess.pgn
import polars as pl
from human_models_by_clock import maia1

OUT = Path("data/analysis/detectors/human")


def game_id(h) -> str:  # as in detector_positions.py
    link = h.get("GameURL", h.get("Site", ""))
    return link if link.startswith("http") else " | ".join(h.get(k, "?") for k in ("Event", "Date", "Round", "White", "Black"))


if __name__ == "__main__":
    from fishy.features.otter import OtterQuery, load_otter, otter_probabilities

    OUT.mkdir(parents=True, exist_ok=True)
    line = {}
    with open("data/raw/niemann_report_events.pgn") as f:
        while (g := chess.pgn.read_game(f)) is not None:
            line[game_id(g.headers)] = [m.uci() for m in g.mainline_moves()]
    d = pl.read_parquet("data/analysis/detectors/niemann.parquet").with_columns(day=pl.col("date").str.to_date("%Y.%m.%d")).sort("day", maintain_order=True)
    known = d.filter(pl.col("elo").is_not_null()).select("day", near="elo").unique("day").sort("day")
    events = pl.read_csv("data/analysis/niemann/events.csv").select("event", event_opp=pl.col("opp_elo").cast(pl.Int64))
    d = (d.join_asof(known, on="day", strategy="nearest").join(events, on="event", how="left", maintain_order="left")
         .with_columns(elo=pl.coalesce("elo", "near"), opp_elo=pl.coalesce("opp_elo", "event_opp"))
         .with_columns(history=pl.struct("game", "ply").map_elements(lambda r: " ".join(line[r["game"]][: r["ply"]]), return_dtype=pl.String)))
    d = d.select("event", "date", "game", "ply", "fen", "played", "n_legal", "elo", "opp_elo", "history")
    assert not any(d.null_count().row(0)), d.null_count()
    for r in d.sample(200, seed=0).iter_rows(named=True):  # the history really leads to the position
        b = chess.Board()
        for m in r["history"].split():
            b.push_uci(m)
        assert b.fen() == r["fen"], (b.fen(), r["fen"])
    d.write_parquet(OUT / "positions.parquet")
    print(len(d), "positions", flush=True)
    start = time.time()
    maia1(OUT / "positions.parquet", OUT / "maia1.parquet")
    print(f"Maia-1 done, {time.time() - start:.0f} s", flush=True)
    net = load_otter()
    q = [OtterQuery(r["fen"], r["elo"], r["opp_elo"], "900+10", 450.0, r["history"].split()) for r in d.iter_rows(named=True)]
    pl.DataFrame({"otter": [json.dumps(p) for p in otter_probabilities(net, q)]}).write_parquet(OUT / "otter.parquet")
    print(f"Otter done, {time.time() - start:.0f} s", flush=True)
