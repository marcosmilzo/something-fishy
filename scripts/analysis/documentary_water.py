"""The film's moving water without anything on it, as a video to put behind the owner. Makes a copy of the slides whose first picture is only the water, then films it.

    uv run python scripts/analysis/documentary_water.py          # writes data/film/water/01_two_moves.mp4 (25 s; the name comes from the first slide)

Needs data/film/make_videos (documentary_videos.swift).
"""
import subprocess
from pathlib import Path

page = Path("docs/post/documentary_film.html").read_text()
mark = "scenes: { twoMoves,"
assert page.count(mark) == 1
out = Path("data/film/water")
out.mkdir(parents=True, exist_ok=True)
(out / "water.html").write_text(page.replace(mark, "scenes: { twoMoves: water,"))
subprocess.run(["data/film/make_videos", str(out / "water.html"), str(out), "0", "1", "1"], check=True)
