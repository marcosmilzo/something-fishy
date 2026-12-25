"""Engine pass shared by our Regan and per-move-evidence detectors.

    uv run python scripts/analysis/detector_positions.py online     # 2,400 rapid players, Lichess Nov 2025, one game each
    uv run python scripts/analysis/detector_positions.py masters    # classical games of masters (otb_master_games.py)
    uv run python scripts/analysis/detector_positions.py niemann    # his games in the report's events (niemann_games_coverage.py)

Writes data/analysis/detectors/<set>.parquet. Stockfish, 5 best moves, 8 processes. Nodes per position: 20,000 for the two
over-the-board sets (they are compared with each other), 10,000 for online. About 30 minutes for all three.
Add --limit 80 for a quick trial.
"""

import argparse
import random
import re
import time
from concurrent.futures import ProcessPoolExecutor
from io import StringIO
from pathlib import Path

import chess
import chess.pgn
import polars as pl

from fishy.features.choices import add_values, decisions

OUT = Path("data/analysis/detectors")
HANS = re.compile(r"niemann", re.IGNORECASE)


def work(job):
    texts, nodes, source = job
    rows = []
    for text in texts:
        g = chess.pgn.read_game(StringIO(text))
        h = g.headers
        color = chess.WHITE if h["Subject"] == "White" else chess.BLACK
        me, you = ("White", "Black") if color else ("Black", "White")
        elo = h.get(f"{me}Elo", "")
        link = h.get("GameURL", h.get("Site", ""))  # outside Lichess "Site" is only a city, shared by many games
        link = link if link.startswith("http") else " | ".join(h.get(k, "?") for k in ("Event", "Date", "Round", "White", "Black"))
        meta = {"set": source, "game": link, "player": h[me], "elo": int(elo) if elo.isdigit() else None,
                "opp_elo": int(e) if (e := h.get(f"{you}Elo", "")).isdigit() else None, "white": bool(color), "event": h.get("ReportEvent", h.get("Event")),
                "date": h.get("ReportDate", h.get("UTCDate", h.get("Date")))}
        rows += [meta | d for d in decisions(g, color)]
    return add_values(rows, nodes)


def online(path: Path) -> list[str]:
    rng, bands, players = random.Random(0), {}, set()
    games = ["[Event " + t.strip() for t in ("\n" + path.read_text()).split("\n[Event ")[1:]]
    rng.shuffle(games)
    for g in games:
        tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE))
        side = rng.choice(("White", "Black"))
        band = min(2200, int(tag[f"{side}Elo"]) // 200 * 200)
        if tag.get(f"{side}Title") != "BOT" and band >= 800 and tag[side] not in players and g.count("%clk") >= 40 and len(bands.setdefault(band, [])) < 300:
            players.add(tag[side])
            bands[band].append(f'[Subject "{side}"]\n{g}')
    print({b: len(v) for b, v in sorted(bands.items())})
    return [g for v in bands.values() for g in v]


def split(path: Path) -> list[str]:
    return [t.strip() for t in re.split(r"\n\n(?=\[)", path.read_text()) if t.strip()]


def niemann() -> list[str]:
    out = split(Path("data/raw/niemann_report_events.pgn"))
    return [f'[Subject "{"White" if HANS.search(re.search(r"White .*", g)[0]) else "Black"}"]\n{g}' for g in out]


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("source", choices=("online", "masters", "niemann"))
ap.add_argument("--nodes", type=int)
ap.add_argument("--limit", type=int)
if __name__ == "__main__":
    a = ap.parse_args()
    texts = {"online": lambda: online(Path("data/raw/sample_2025-11_20000_rapid.pgn")), "masters": lambda: split(Path("data/raw/otb_masters.pgn")),
             "niemann": niemann}[a.source]()
    nodes = a.nodes or (10_000 if a.source == "online" else 20_000)
    random.Random(1).shuffle(texts)
    texts = texts[: a.limit]
    start = time.time()
    with ProcessPoolExecutor(8) as ex:
        rows = [r for part in ex.map(work, [(texts[i : i + 5], nodes, a.source) for i in range(0, len(texts), 5)]) for r in part]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{a.source}{'_trial' if a.limit else ''}.parquet"
    df = pl.DataFrame(rows, infer_schema_length=None)
    df.write_parquet(path)
    print(f"{len(texts)} player-games, {nodes} nodes, {len(df)} decisions, best move played {(df['rank'] == 1).mean():.1%}, {time.time() - start:.0f} s -> {path}")
