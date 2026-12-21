"""Find public chess game datasets that already include engine analysis.

Searches GitHub repos (authenticated `gh` CLI) and Hugging Face datasets (public API).
Writes CSVs to data/analysis/.

    uv run python scripts/analysis/find_analysed_datasets.py
"""

import json
import subprocess
import time
from pathlib import Path

import httpx
import polars as pl

GH_QUERIES = [
    "lichess dataset",
    "lichess analysis",
    "lichess evaluations",
    "lichess stockfish",
    "lichess parquet",
    "chess dataset stockfish",
    "chess evaluations dataset",
    "chess centipawn",
    "chess games dataset",
    "chess blunder dataset",
]
HF_QUERIES = ["lichess", "chess stockfish", "chess evaluations", "chess games", "chess positions", "chess cheat"]
GH_FIELDS = "fullName,description,stargazersCount,updatedAt,url,size"
OUT = Path("data/analysis")


def gh_search(q: str) -> list[dict]:
    r = subprocess.run(["gh", "search", "repos", q, "--limit", "40", "--json", GH_FIELDS],
                       capture_output=True, text=True, check=True)
    rows = json.loads(r.stdout)
    for row in rows:
        row["query"] = q
    time.sleep(2.5)  # search API: 30 requests/minute
    return rows


def hf_search(q: str) -> list[dict]:
    r = httpx.get("https://huggingface.co/api/datasets",
                  params={"search": q, "limit": 100, "full": "true"}, timeout=30)
    r.raise_for_status()
    return [{
        "id": d["id"], "downloads": d.get("downloads", 0), "likes": d.get("likes", 0),
        "lastModified": d.get("lastModified"),
        "description": (d.get("description") or "")[:200].replace("\n", " "),
        "tags": ", ".join(t for t in d.get("tags", []) if not t.startswith(("region:", "library:"))),
        "query": q,
    } for d in r.json()]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    gh_rows = [r for q in GH_QUERIES for r in gh_search(q)]
    if not gh_rows:
        raise SystemExit("GitHub search returned nothing; check `gh auth status` and the queries")
    gh = pl.DataFrame(gh_rows)
    gh = (gh.group_by("fullName").agg(pl.all().exclude("query").first(),
                                      pl.col("query").unique().str.join("; "))
            .sort("stargazersCount", descending=True))
    gh.write_csv(OUT / "github_datasets.csv")

    hf = pl.DataFrame([r for q in HF_QUERIES for r in hf_search(q)])
    hf = (hf.group_by("id").agg(pl.all().exclude("query").first(),
                                pl.col("query").unique().str.join("; "))
            .sort("downloads", descending=True))
    hf.write_csv(OUT / "hf_datasets.csv")

    with pl.Config(tbl_rows=50, fmt_str_lengths=100, tbl_width_chars=230):
        print(f"GitHub: {gh.height} repos")
        print(gh.select("fullName", "stargazersCount", "size", "description").head(50))
        print(f"Hugging Face: {hf.height} datasets")
        print(hf.select("id", "downloads", "likes", "description").head(50))


if __name__ == "__main__":
    main()
