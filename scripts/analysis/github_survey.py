"""Survey GitHub for chess cheat-detection projects (uses the authenticated `gh` CLI).

Runs several repository searches, de-duplicates, and writes a CSV sorted by stars.

    uv run python scripts/analysis/github_survey.py --out data/analysis/github_repos.csv
"""

import argparse
import json
import subprocess
from pathlib import Path

import polars as pl

QUERIES = [
    "chess cheat detection",
    "chess cheating detection",
    "chess anti-cheat",
    "chess fair play detection",
    "chess engine detection",
    "chess cheater",
    "lichess cheat",
    "lichess cheating",
    "chess centaur detection",
    "chess cheat maia",
    "chess engine assistance detection",
    "chess fairplay",
]
FIELDS = "fullName,description,stargazersCount,forksCount,updatedAt,language,url,isArchived,license"


def search(q: str, limit: int) -> list[dict]:
    out = subprocess.run(
        ["gh", "search", "repos", q, "--limit", str(limit), "--json", FIELDS],
        check=True, capture_output=True, text=True,
    ).stdout
    rows = json.loads(out)
    for r in rows:
        r["query"] = q
        r["license"] = (r.get("license") or {}).get("key")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50, help="results per query")
    ap.add_argument("--out", type=Path, default=Path("data/analysis/github_repos.csv"))
    args = ap.parse_args()

    rows = [r for q in QUERIES for r in search(q, args.limit)]
    df = (
        pl.DataFrame(rows)
        .group_by("fullName")
        .agg(
            pl.col("description").first(), pl.col("stargazersCount").first().alias("stars"),
            pl.col("forksCount").first().alias("forks"), pl.col("updatedAt").first(),
            pl.col("language").first(), pl.col("license").first(), pl.col("isArchived").first(),
            pl.col("url").first(), pl.col("query").unique().str.join("; ").alias("queries"),
        )
        .sort("stars", descending=True)
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.write_csv(args.out)
    print(f"{df.height} unique repos -> {args.out}")
    with pl.Config(tbl_rows=60, fmt_str_lengths=90, tbl_width_chars=220):
        print(df.select("fullName", "stars", "updatedAt", "language", "description").head(60))


if __name__ == "__main__":
    main()
