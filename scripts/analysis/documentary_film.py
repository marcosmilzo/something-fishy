"""Builds the documentary's one page: all moving pictures in the order of the story, with a timeline and stops for the speaker. docs/post/documentary.md

    uv run python scripts/analysis/documentary_film.py          # writes docs/post/documentary_film.html (opens without internet)

Keys: space = pause or go on, right = next step, left = one step back, down and up = next and previous picture, T = timeline, S = wait at each step or run through,
R = restart the picture, F = full screen. The buttons appear when the mouse moves.
"""

from pathlib import Path

import documentary_frames
import documentary_papers

HERE, OUT = Path(__file__).parent, Path("docs/post/documentary_film.html")

if __name__ == "__main__":
    page = (HERE / "documentary_film.template.html").read_text()
    for mark, code in (("/*FRAMES*/", documentary_frames.build()), ("/*PAPERS*/", documentary_papers.build())):
        assert page.count(mark) == 1
        page = page.replace(mark, "\n" + code)
    OUT.write_text(page)
    print(OUT, len(page) // 1000, "kB")
