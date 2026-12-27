"""One blitz game each of many more players rated 2400 and up, for the correction layer (owner's yes: 2026-12-27).

    uv run python scripts/download/strong_blitz.py

Reads Lichess's file of November 2025 as a stream (https://database.lichess.org, CC0) and saves only the games we keep. Same rules as for our first
10,000 blitz games: rated blitz, clock times, at least 40 of them, no computers (title BOT); players and games we already have are left out.
Stops at 480 new players (about 82% of the strong ones could be trusted so far, so about 390 of them) or after 200 MB of traffic, whichever comes first.
Writes data/raw/strong_blitz/games.pgn and players.parquet (player, elo, game, side, time_control).
"""

import io
import re
import time
from pathlib import Path

import chess.pgn
import httpx
import polars as pl
import zstandard

from fishy.ingest.lichess_dump import (
    GameFilter,
    _iter_raw_games,
    _IterStream,
    month_url,
)

OUT, WANTED, MOST_MB, LOWEST = Path("data/raw/strong_blitz"), 480, 200, 2400
if (OUT / "players.parquet").exists():
    raise SystemExit("already there")
OUT.mkdir(parents=True, exist_ok=True)
old = Path("data/raw/sample_2025-11_10000_blitz.pgn").read_text()
seen_games = set(re.findall(r'^\[Site "([^"]*)"\]', old, re.MULTILINE))
seen = {p.lower() for p in re.findall(r'^\[(?:White|Black) "([^"]*)"\]', old, re.MULTILINE)}
flt, rows, texts, blitz, start = GameFilter(events=("Rated Blitz game",)), [], [], 0, time.time()
with httpx.stream("GET", month_url("2025-11"), timeout=60, follow_redirects=True) as answer:
    answer.raise_for_status()
    print(f"whole file: {int(answer.headers.get('content-length', 0)) / 1e9:.1f} GB; we read only its beginning", flush=True)
    reader = zstandard.ZstdDecompressor(max_window_size=2**31).stream_reader(_IterStream(answer.iter_raw()), read_across_frames=True)
    for tag, text in _iter_raw_games(io.TextIOWrapper(reader, encoding="utf-8")):
        if answer.num_bytes_downloaded > MOST_MB * 1e6:
            print("stopped: traffic limit reached")
            break
        if not flt.header_ok(tag):
            continue
        blitz += 1
        if max(int(tag["WhiteElo"]), int(tag["BlackElo"])) < LOWEST or tag["Site"] in seen_games or text.count("%clk") < 40:
            continue
        new = [s for s in ("White", "Black") if int(tag[f"{s}Elo"]) >= LOWEST and tag.get(f"{s}Title") != "BOT" and tag[s].lower() not in seen]
        if not new or not flt.game_ok(chess.pgn.read_game(io.StringIO(text))):
            continue
        texts.append(text.strip())
        for s in new:
            seen.add(tag[s].lower())
            rows.append({"player": tag[s], "elo": int(tag[f"{s}Elo"]), "game": tag["Site"], "side": s, "time_control": tag["TimeControl"]})
        if len(rows) >= WANTED:
            break
    traffic = answer.num_bytes_downloaded / 1e6
(OUT / "games.pgn").write_text("\n\n\n".join(texts) + "\n")
d = pl.DataFrame(rows)
d.write_parquet(OUT / "players.parquet")
print(f"{len(d)} new players from 2400 up in {len(texts)} games; read {blitz} blitz games, {traffic:.0f} MB of traffic, {time.time() - start:.0f} s; dates {set(re.findall(r'UTCDate .([0-9.]+)', ' '.join(texts)))}")
