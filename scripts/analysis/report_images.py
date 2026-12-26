# /// script
# requires-python = ">=3.12"
# dependencies = ["pymupdf"]
# ///
"""How are the Strength Score charts stored in the Niemann report: as drawings or pictures, and how sharp?

    uv run --script scripts/analysis/report_images.py [--save DIR]        # --save writes the original pictures of pages 16 and 37-50
"""

import argparse
from pathlib import Path

import pymupdf

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--save", type=Path)
a = ap.parse_args()
doc = pymupdf.open("docs/literature/papers/chesscom-niemann-report-2022.pdf")
for n in (12, 16, *range(37, 51)):
    page = doc[n - 1]
    print(n, "drawings", len(page.get_drawings()), "pictures", [(i[0], i[2], i[3], i[8]) for i in page.get_images()])
    if a.save and n > 12:
        a.save.mkdir(parents=True, exist_ok=True)
        big = max(page.get_images(), key=lambda i: i[2] * i[3])
        pix = pymupdf.Pixmap(doc, big[0])
        (pymupdf.Pixmap(pymupdf.csRGB, pix) if pix.colorspace and pix.colorspace.n > 3 else pix).save(a.save / f"p{n}.png")
