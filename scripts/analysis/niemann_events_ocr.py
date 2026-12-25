# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["pymupdf", "ocrmac", "pillow"]
# ///
"""Read the events table (page 52, an image) of Chess.com's Niemann report into a CSV, using macOS text recognition.

Each row is checked: event strength minus strength at the time must equal the printed overperformance. Rows that fail are listed.

    uv run --script scripts/analysis/niemann_events_ocr.py
"""

import csv
import re
from pathlib import Path

import pymupdf
from ocrmac import ocrmac
from PIL import Image

PDF = Path("docs/literature/papers/chesscom-niemann-report-2022.pdf")
OUT = Path("data/analysis/niemann")
FIELDS = ["event", "date", "games", "win_rate", "elo", "opp_elo", "t1", "advantage", "even", "disadvantage",
          "strength_at_time", "event_strength", "overperformance"]
# Right edge of each column as a fraction of the table's width, measured on the rendered page.
EDGES = [0.117, 0.186, 0.262, 0.322, 0.391, 0.471, 0.558, 0.621, 0.698, 0.774, 0.857, 0.938, 1.01]
# Number of games the software misses, read by eye on the page.
GAMES = {"13th Foxwoods": 8, "14th Philadelphia": 8, "1st Easter": 8, "3rd DC": 6, "121st US Open": 8, "99th Edward": 8,
         "26th Chicago": 7, "Guimaraes": 8, "47th Annual": 7, "4th Sharjah": 9, "12th Philadelphia Open": 9, "Stepan": 8,
         "TCh-TUR": 5}

OUT.mkdir(parents=True, exist_ok=True)
page = pymupdf.open(PDF)[51]
pix = page.get_pixmap(dpi=500)
im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
w, h = im.size
table = im.crop((int(w * 0.027), int(h * 0.108), int(w * 0.982), int(h * 0.732)))
words, n = [], 8
for k in range(n):  # recognise in strips: one full page is too dense
    top, bottom = max(0, int(table.height * k / n) - 60), min(table.height, int(table.height * (k + 1) / n) + 60)
    strip = table.crop((0, top, table.width, bottom))
    for text, _, (x, y, bw, bh) in ocrmac.OCR(strip, recognition_level="accurate", language_preference=["en-US"]).recognize():
        at = top + (1 - y - bh / 2) * strip.height
        if table.height * k / n <= at < table.height * (k + 1) / n:  # the overlap belongs to the neighbouring strip
            words.append((at, x + bw / 2, x, text))
words.sort()
rows, current = [], []
for word in words:
    if current and word[0] - current[-1][0] > table.height / 82 * 0.45:
        rows.append(current)
        current = []
    current.append(word)
rows.append(current)

parsed, bad = {}, []
for row in rows:
    cells = [""] * len(EDGES)
    for _, mid, _, text in sorted(row, key=lambda r: r[2]):
        i = next((i for i, e in enumerate(EDGES) if mid < e), len(EDGES) - 1)
        cells[i] = (cells[i] + " " + text).strip()
    centre = sum(r[0] for r in row) / len(row)
    for i in range(2, len(EDGES)):  # read missed cells again, enlarged
        if not re.search(r"\d", cells[i]):
            box = (int(table.width * EDGES[i - 1]), int(centre - 26), int(table.width * min(1, EDGES[i])), int(centre + 26))
            cell = table.crop(box).resize(((box[2] - box[0]) * 3, 156))
            cells[i] = " ".join(t for t, *_ in ocrmac.OCR(cell, recognition_level="accurate", language_preference=["en-US"]).recognize())
    rec = dict(zip(FIELDS, cells, strict=True))
    if not rec["games"]:
        rec["games"] = str(next((n for name, n in GAMES.items() if rec["event"].startswith(name)), ""))
    try:
        for f in FIELDS[2:]:
            rec[f] = float(rec[f].split()[0].strip("%").replace(",", "."))
        ok = abs(rec["event_strength"] - rec["strength_at_time"] - rec["overperformance"]) < 0.011
        ok &= abs(rec["advantage"] + rec["even"] + rec["disadvantage"] - 100) < 0.03
    except (ValueError, IndexError):
        ok = False
    if ok:
        parsed[(rec["event_strength"], rec["overperformance"])] = rec
    else:
        bad.append(cells)
with open(OUT / "events.csv", "w", newline="") as fh:
    out = csv.DictWriter(fh, FIELDS)
    out.writeheader()
    out.writerows(parsed.values())
print(f"{len(parsed)} rows pass both checks -> {OUT / 'events.csv'}; {len(bad)} did not:")
for b in bad:
    print("  ", b)
