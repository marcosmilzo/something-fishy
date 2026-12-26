# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["pymupdf", "ocrmac", "pillow"]
# ///
"""For which players does Chess.com's Niemann report show Strength Scores, and in which chart? Reads the text inside the pictures.

    uv run --script scripts/analysis/strength_score_charts.py [--png DIR]        # macOS only; --png also saves the pages as pictures

Pages: 12, 16, 17 (bar charts), 23-35 (scores per game), 37-50 (scores per event), 52 (table).
"""

import argparse
from io import BytesIO
from pathlib import Path

import pymupdf
from ocrmac import ocrmac
from PIL import Image

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--png", type=Path)
a = ap.parse_args()
doc = pymupdf.open("docs/literature/papers/chesscom-niemann-report-2022.pdf")
for n in [12, 16, 17, *range(23, 36), *range(37, 51)]:
    im = Image.open(BytesIO(doc[n - 1].get_pixmap(dpi=300).tobytes("png")))
    if a.png:
        a.png.mkdir(parents=True, exist_ok=True)
        im.resize((im.width // 2, im.height // 2)).save(a.png / f"p{n:02d}.png")
    found = [t for t, *_ in ocrmac.OCR(im, recognition_level="accurate").recognize()]
    words = [t for t in found if any(c.isalpha() for c in t)]
    print(f"p{n}: " + " | ".join(words if n > 17 else words[-45:])[:900 if n > 17 else 1500])
