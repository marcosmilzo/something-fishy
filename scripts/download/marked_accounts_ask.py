"""Which frequent players of the May 2026 file are the marked ones, and how old were their accounts? For scripts/analysis/marked_accounts_score.py.

    uv run python scripts/download/marked_accounts_ask.py        # after marked_accounts_count.py

Asks Lichess's official interface (POST /api/users, 300 public names at a time, a pause in between) about everyone with at least 10 blitz games with clock times
in the file. No games are downloaded, no login. After a "too many requests" answer it stops; run again to start over.
Writes data/external/lichess/marked_2026-05.parquet (local only); prints counts, no names.
"""

import time
from pathlib import Path

import httpx
import polars as pl

OUT, PAUSE = Path("data/external/lichess/marked_2026-05.parquet"), 8
d = pl.read_parquet("data/analysis/marked_games.parquet").filter(pl.col("clocks") >= 40)
s = pl.concat([d["white"], d["black"]]).value_counts()
names, rows = sorted(s.filter(pl.col("count") >= 10)["white"].str.to_lowercase().to_list()), []
print(f"{len(names)} players to ask about")
for i in range(0, len(names), 300):
    r = httpx.post("https://lichess.org/api/users", content=",".join(names[i : i + 300]), headers={"Content-Type": "text/plain", "Accept": "application/json", "User-Agent": "chess research script"}, timeout=60)
    if r.status_code == 429:
        raise SystemExit("Lichess asks us to slow down: wait a few minutes and run again")
    r.raise_for_status()
    rows += [{"id": u["id"], "title": u.get("title"), "marked": bool(u.get("tosViolation")), "closed": bool(u.get("disabled")), "created": u.get("createdAt")} for u in r.json()]
    time.sleep(PAUSE)
a = pl.DataFrame(rows, schema={"id": pl.String, "title": pl.String, "marked": pl.Boolean, "closed": pl.Boolean, "created": pl.Int64})
a.write_parquet(OUT)
print(f"{len(a)} found; marked {a['marked'].sum()}, closed {a['closed'].sum()}, neither {(~a['marked'] & ~a['closed']).sum()}, computers {(a['title'] == 'BOT').sum()}")
