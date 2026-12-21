"""Fetch README + basic metadata for a list of GitHub repos (authenticated `gh` CLI).

Writes one Markdown file per repo to --out and a summary CSV.

    uv run python scripts/analysis/fetch_readmes.py scripts/analysis/github_detection_repos.txt
"""

import argparse
import base64
import json
import subprocess
from pathlib import Path

import polars as pl


def gh_api(path: str) -> dict | None:
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_list", type=Path)
    ap.add_argument("--out", type=Path, default=Path("data/analysis/readmes"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    repos = [ln.strip() for ln in args.repo_list.read_text().splitlines()
             if ln.strip() and not ln.startswith("#")]
    rows = []
    for full in repos:
        meta = gh_api(f"repos/{full}") or {}
        readme = gh_api(f"repos/{full}/readme")
        text = base64.b64decode(readme["content"]).decode("utf-8", "replace") if readme else ""
        tree = gh_api(f"repos/{full}/git/trees/HEAD?recursive=1") or {}
        files = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
        rows.append({
            "repo": full, "stars": meta.get("stargazers_count"), "pushed_at": meta.get("pushed_at"),
            "created_at": meta.get("created_at"), "language": meta.get("language"),
            "license": (meta.get("license") or {}).get("spdx_id"), "archived": meta.get("archived"),
            "readme_chars": len(text), "n_files": len(files),
            "has_ipynb": any(f.endswith(".ipynb") for f in files),
            "mentions_maia": "maia" in text.lower(), "mentions_lichess": "lichess" in text.lower(),
        })
        (args.out / f"{full.replace('/', '__')}.md").write_text(
            f"# {full}\n\nfiles ({len(files)}): {', '.join(files[:60])}\n\n---\n\n{text}")
        print(f"{full}: readme {len(text)} chars, {len(files)} files")
    pl.DataFrame(rows).write_csv(args.out.parent / "detection_repos_meta.csv")


if __name__ == "__main__":
    main()
