"""Peer review of the command: does it run on Chess.com PGN files (never tried from a file before), on both Chess.com paths, and on bad input?

    uv run python scripts/analysis/review_command_check.py

Builds one PGN file per case from the saved Titled Tuesday events (first player found with enough games), runs scripts/judge_player.py on it and prints only
the headline and warnings, no names. Files go to data/analysis/judge/ (local).
"""

import subprocess
import sys
from pathlib import Path

from titled_tuesday_check import events

OUT = Path("data/analysis/judge/review_inputs")


def run(label: str, text: str, name: str, *extra: str) -> None:
    path = OUT / f"{label}.pgn"
    path.write_text(text)
    r = subprocess.run([sys.executable, "scripts/judge_player.py", str(path), "--player", name, *extra], capture_output=True, text=True)
    lines = [x for x in r.stdout.splitlines() if x.startswith(("#", "Games judged", "CANNOT", "**Warning"))]
    print(f"{label}: exit {r.returncode}; " + (" | ".join(lines[:3]) if lines else r.stderr.strip().splitlines()[-1][:200]))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    seen = events()
    mine = {n: [g for g, _ in gs if g.get("pgn")] for n, gs in seen.items()}
    ratings = {n: [g[("white", "black")[s]]["rating"] for g, s in gs] for n, gs in seen.items()}

    def first(lo, hi):
        return next(n for n in sorted(mine) if len(mine[n]) >= 25 and all(lo <= r < hi for r in ratings[n]) and n.replace("-", "").replace("_", "").isalnum())

    strong, lower = first(2450, 3100), first(1500, 2350)
    run("chesscom_titled", "\n\n".join(g["pgn"] for g in mine[strong]), strong, "--site", "chesscom", "--title", "GM")
    run("chesscom_strong_no_title", "\n\n".join(g["pgn"] for g in mine[strong]), strong, "--site", "chesscom")
    run("chesscom_ordinary", "\n\n".join(g["pgn"] for g in mine[lower]), lower, "--site", "chesscom")
    run("empty_file", "", lower, "--site", "chesscom")
    run("wrong_name", "\n\n".join(g["pgn"] for g in mine[lower]), "nobody123", "--site", "chesscom")
    import re

    run("unknown_rating", re.sub(r'\[(White|Black)Elo "\d+"\]', r'[\1Elo "?"]', "\n\n".join(g["pgn"] for g in mine[lower])), lower, "--site", "chesscom")


if __name__ == "__main__":
    main()
