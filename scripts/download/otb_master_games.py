"""Honest comparison group for over-the-board chess: classical games between rated masters from Lichess's broadcast archive.

Streams the monthly files, keeps games where both players are rated 2200+, the first clock shows an hour or more, and Hans
Niemann is not playing. Then takes one side of each game, at most 3 games per player, spread over rating bands.
Source: https://database.lichess.org/broadcast/ (CC BY-SA 4.0).

    uv run python scripts/download/otb_master_games.py
"""

import io
import random
import re
import time
from collections import Counter
from pathlib import Path

import httpx
import zstandard

BASE = "https://database.lichess.org/broadcast/lichess_db_broadcast_{}.pgn.zst"
OUT = Path("data/raw/otb_masters.pgn")
MONTHS = [f"2021-{m:02d}" for m in range(7, 13)] + [f"2022-{m:02d}" for m in (3, 4, 5, 6)]
BANDS = [2200, 2300, 2400, 2500, 2600, 2700]
PER_BAND = 220

pool: dict[int, list[tuple[str, str, str]]] = {b: [] for b in BANDS}
seen = set()
with httpx.Client(timeout=120) as web:
    for month in MONTHS:
        r = web.get(BASE.format(month))
        r.raise_for_status()
        text = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(r.content), read_across_frames=True),
                                encoding="utf-8", errors="replace").read()
        for g in re.split(r"\n\n(?=\[)", text):
            tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE))
            clock = re.search(r"%clk (\d+):", g)
            key = g.split("\n\n")[-1][:900]
            if (not clock or int(clock[1]) < 1 or g.count("%clk") < 50 or key in seen or tag.get("Variant", "Standard") != "Standard"
                    or "niemann" in (tag.get("White", "") + tag.get("Black", "")).lower() or tag.get("Result") not in ("1-0", "0-1", "1/2-1/2")
                    or not all(tag.get(e, "").isdigit() and 2200 <= int(tag[e]) < 2900 for e in ("WhiteElo", "BlackElo"))):
                continue  # ratings from 2900 up are engine matches (TCEC), not people
            seen.add(key)
            for side in ("White", "Black"):
                pool[min(2700, int(tag[f"{side}Elo"]) // 100 * 100)].append((g.strip(), side, tag[side]))
        print(month, {b: len(v) for b, v in pool.items()}, flush=True)
        time.sleep(1)

rng, per_player, used, out = random.Random(0), Counter(), set(), []
for band in reversed(BANDS):  # the strongest are the rarest, so they choose first
    rng.shuffle(pool[band])
    n = 0
    for g, side, name in pool[band]:
        if n < PER_BAND and per_player[name] < (6 if band == 2700 else 3) and g not in used:
            per_player[name] += 1
            used.add(g)
            out.append(f'[Subject "{side}"]\n{g}')
            n += 1
    print(band, n)
OUT.write_text("\n\n".join(out) + "\n")
print(f"{len(out)} player-games, {len(per_player)} players -> {OUT}")
