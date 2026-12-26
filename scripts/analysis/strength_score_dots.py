"""Read the Strength Score of every tournament off the dot charts of Chess.com's Niemann report (pages 37-49), and measure the reading error.

    uv run --with pillow python scripts/analysis/strength_score_dots.py

Needs the pictures from report_images.py --save data/analysis/niemann/charts. Blue dots: x = age, y = score, area = number of moves.
Only complete, round dots are kept: dots that touch another dot or hide behind an orange one are dropped, because their centre is uncertain.
Check: Niemann's dots against the exact table of page 52. Writes data/analysis/niemann/peer_scores.csv.
"""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
from PIL import Image
from scipy import ndimage

D = Path("data/analysis/niemann")
# Birth dates from public player profiles, written from memory; match_peer_events.py checks them: a wrong one shifts every event of a player.
BORN = {37: ("Niemann", date(2003, 6, 20)), 38: ("Abdusattorov", date(2004, 9, 18)), 39: ("Carlsen", date(1990, 11, 30)),
        40: ("Deac", date(2001, 10, 8)), 41: ("Erigaisi", date(2003, 9, 3)), 42: ("Esipenko", date(2002, 3, 22)),
        43: ("Firouzja", date(2003, 6, 18)), 44: ("Gukesh", date(2006, 5, 29)), 45: ("Keymer", date(2004, 11, 15)),
        46: ("Praggnanandhaa", date(2005, 8, 10)), 47: ("Nihal", date(2004, 7, 13)), 48: ("Van Foreest", date(1999, 4, 30)),
        49: ("Xiong", date(2000, 10, 30))}


def dots(page):
    a = np.asarray(Image.open(D / f"charts/p{page}.png").convert("RGB")).astype(int)
    r, b = a[..., 0], a[..., 2]
    tall = a.shape[0] > 1200  # two charts are drawn at another scale; grid lines measured in the pictures
    x12, year, y100, ten = (341.5, 187.4, 167, 205.7) if tall else (315.5, 200.6, 154, 211.1)
    left, right = x12 - year, x12 + 7 * year
    blue = (b - r > 40) & (b > 120)
    blue[:, : int(left) - 12] = blue[:, int(right) + 2 :] = False
    orange = (r - b > 60) & (r > 200)
    near_orange = ndimage.binary_dilation(orange, iterations=3)
    label, n = ndimage.label(blue, np.ones((3, 3)))
    out = []
    for i, box in enumerate(ndimage.find_objects(label), 1):
        m = label[box] == i
        h, w, area = *m.shape, m.sum()
        round_ = abs(h - w) <= max(2, 0.12 * max(h, w)) and 0.68 <= area / (h * w) <= 1
        dark = (r[box][m] < 65).mean() > 0.05 and area > 60  # two dots on top of each other are darker
        y, x = np.array(ndimage.center_of_mass(m)) + [box[0].start, box[1].start]
        if area < 6 or not round_ or dark or (near_orange[box] & m).any() or x > right - 2 or x < left + 2:
            continue
        out.append((12 + (x - x12) / year, 100 - 10 * (y - y100) / ten, int(area)))
    return out, n


rows = []
for p, (name, born) in BORN.items():
    good, n = dots(p)
    print(f"{name:15} {len(good)} clean dots of {n} blue shapes")
    rows += [(name, born + timedelta(days=age * 365.2425), round(s, 2), area) for age, s, area in good]
d = pl.DataFrame(rows, schema=["player", "date", "score", "area"], orient="row")
d.write_csv(D / "peer_scores.csv")

t = pl.read_csv(D / "events.csv").with_columns(pl.col("date").str.to_date("%Y.%m.%d", strict=False)).drop_nulls("date")
found = []
for _, when, s, _ in d.filter(player="Niemann").iter_rows():
    k = t.with_columns(gap=(pl.lit(when) - pl.col("date")).dt.total_days(), err=pl.lit(s) - pl.col("event_strength")).filter(pl.col("gap").abs() <= 12)
    if len(k):
        found.append(k.sort(pl.col("err").abs()).select("gap", "err", "event").row(0))
e = np.array([f[1] for f in found])
gap = np.array([f[0] for f in found])
ok = np.abs(e) < 1
print(f"\nCheck on Niemann: {len(found)} dots with a table event within 12 days, {ok.sum()} agree within 1 point")
print(f"  score error (agreeing ones): mean {e[ok].mean():+.2f}, typical {np.abs(e[ok]).mean():.2f}, largest {np.abs(e[ok]).max():.2f}")
print(f"  date error in days: median {np.median(gap[ok]):+.0f}, range {gap[ok].min()} to {gap[ok].max()}")
print("  not agreeing:", [(f[2], f[0], round(f[1], 1)) for f, k in zip(found, ok) if not k])
