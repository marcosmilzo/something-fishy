# /// script
# requires-python = ">=3.12"
# dependencies = ["pymupdf"]
# ///
"""Text of a PDF page by page, or pictures of chosen pages (for charts and scanned tables).

    uv run --script scripts/analysis/read_pdf.py FILE.pdf                       # all text, plus words and images per page
    uv run --script scripts/analysis/read_pdf.py FILE.pdf --pages 5 52 --png DIR --dpi 120
"""

import argparse
import re
from pathlib import Path

import pymupdf

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("pdf", type=Path)
ap.add_argument("--pages", type=int, nargs="+")
ap.add_argument("--png", type=Path)
ap.add_argument("--dpi", type=int, default=120)
a = ap.parse_args()
doc = pymupdf.open(a.pdf)
for n in a.pages or range(1, doc.page_count + 1):
    page = doc[n - 1]
    if a.png:
        a.png.mkdir(parents=True, exist_ok=True)
        page.get_pixmap(dpi=a.dpi).save(a.png / f"{a.pdf.stem}-p{n:03d}.png")
        continue
    text = re.sub(r"\n\s*\n+", "\n", re.sub(r" {2,}", "  ", page.get_text(sort=True)))
    print(f"##### PAGE {n} ({len(text.split())} words, {len(page.get_images())} images)\n{text}")
