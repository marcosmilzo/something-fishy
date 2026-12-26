"""Which details does Lichess's list-of-users answer really contain?  uv run python scripts/analysis/lichess_account_fields.py

Three players from our blitz sample; prints the field names, how many of our saved accounts lack each value, and one player's games per type.
"""

import httpx
import polars as pl

acc = pl.read_parquet("data/external/lichess/accounts.parquet")
print("missing in our file:", dict(zip(acc.columns, acc.null_count().row(0), strict=True)))
names = acc.filter(pl.col("created").is_not_null())["id"].head(3).to_list()
r = httpx.post("https://lichess.org/api/users", content=",".join(names), headers={"Content-Type": "text/plain", "Accept": "application/json", "User-Agent": "chess research script"}, timeout=60)
r.raise_for_status()
for u in r.json():
    print(sorted(u), {k: v.get("games") for k, v in u.get("perfs", {}).items() if isinstance(v, dict) and v.get("games")})
