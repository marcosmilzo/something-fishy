"""Stream Lichess's over-the-board broadcast archive and keep only Hans Niemann's games.

Nothing but his games is written to disk. Source: https://database.lichess.org/broadcast/ (CC BY-SA 4.0).

    uv run python scripts/download/niemann_games.py --first 2020-01 --last 2022-09
"""

import argparse
import io
import re
import time
from pathlib import Path

import httpx
import zstandard

BASE = "https://database.lichess.org/broadcast/lichess_db_broadcast_{}.pgn.zst"
OUT = Path("data/raw/niemann_otb.pgn")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--first", default="2020-01")
ap.add_argument("--last", default="2022-09")
a = ap.parse_args()
y, m = map(int, a.first.split("-"))
months = []
while f"{y}-{m:02d}" <= a.last:
    months.append(f"{y}-{m:02d}")
    y, m = (y, m + 1) if m < 12 else (y + 1, 1)

kept = []
with httpx.Client(timeout=120) as web:
    for month in months:
        r = web.get(BASE.format(month))
        r.raise_for_status()
        text = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(r.content), read_across_frames=True),
                                encoding="utf-8", errors="replace").read()
        games = re.split(r"\n\n(?=\[)", text)
        mine = [g.strip() for g in games if re.search(r'^\[(White|Black) "[^"]*Niemann', g, re.MULTILINE)]
        kept += mine
        print(f"{month}: {len(r.content) / 1e6:5.1f} MB, {len(games)} games, {len(mine)} with Niemann", flush=True)
        time.sleep(1)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n\n".join(kept) + "\n")
print(f"{len(kept)} games -> {OUT} ({OUT.stat().st_size / 1e6:.2f} MB)")
