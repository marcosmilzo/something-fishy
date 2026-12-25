"""Do Chess.com's Strength Score and Ken Regan's screening agree on the same Niemann over-the-board events?

    uv run --script scripts/analysis/niemann_events_ocr.py
    scripts/download/regan_niemann.sh
    uv run python scripts/analysis/strength_vs_regan.py

Regan's ROI is already relative to the player's rating (50 = as expected, about 5 = one standard deviation), so the
fair comparison is with Chess.com's "overperformance", not with the raw Strength Score. Events were paired by hand;
every pair is checked on the win rate and pairs that disagree are printed and left out.
"""

import re
from pathlib import Path

import numpy as np
import polars as pl

# Start of Chess.com's event name -> start of Regan's file name
PAIRS = {
    "Bundesliga 2021": "Bundesliga2022", "COCSA Fall GM 2020": "CCCSAFallGM2020", "49th Annual World Open": "WorldOpenJuly2021",
    "ch-USA Junior 2021": "USAchU20", "TCh-SRB Premier 2021": "SRBchT", "2nd Tras": "TrasosMontes", "Kvika": "ReykjavikOpen",
    "27th Sigeman": "Sigeman", "14th Philadelphia": "PhiladelphiaInternational", "1st Easter": "BassanoEaster",
    "Junior U21": "PlovdivU21", "FIDE Grand Swiss 2021": "FIDEGrandSwiss", "4th Prague": "PragueFestival",
    "7th Sunway": "SunwaySitgesDec2020", "121st US Open": "USOpenAug2021", "Third Sat Mix 157": "NoviSadTS157",
    "55th Capablanca": "HavanaCapa", "SPICE Cup Open 2020": "SPICECup", "Paracin Winter": "ParacinWinter",
    "2nd GM Mix Bassano": "Bassano2GMMix", "Niksic Mem 2021": "PodgoricaNiksic", "8th Sunway": "SunwaySitgesDec2021",
    "National Open 2021": "LasVegasNational", "4th Sharjah": "SharjahMastersG120", "Vladimir Bato": "NiksicKonto",
    "Stepan": "JermukAvagyan", "First GM Mix": "BassanoGMMix", "5th Vergani Cup Jan 2021": "VerganiCupJan2021",
    "President": "PresidentOfUZB", "Vergani Cup Jan 2022": "VerganiCupJan2022", "Third Sat Mix 200": "NoviSadTS200",
    "5th Sharjah": "SharjahMastersMay2022", "Guimaraes": "Guimaeres", "Paracin Orbis": "ParacinOrbis1",
    "St Louis Spring A": "StLouisSpringA", "1st Spring Weekend": "BassanoSpring", "RADNICKI": "BelgradeRadnicki",
    "TCh-TUR": "TURchT",
}
if __name__ == "__main__":
    regan = []
    for line in Path("data/external/regan_niemann/NiemannROI.txt").read_text().splitlines():
        m = re.match(r"\s*\d+\s+([\d.]+)%\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s+([\d.]+)/\s*(\d+)\s+.*?(\d{4})\s+(\S+_SF11\S*)", line)
        if m:
            match, scd, roi, moves, score, games = map(float, m.groups()[:6])
            regan.append({"file": m[8], "match": match, "scaled_loss": scd, "roi": roi, "moves": moves, "games": games,
                          "win": 100 * score / games})
    chesscom = pl.read_csv("data/analysis/niemann/events.csv").to_dicts()
    rows, rejected, partial = [], [], []
    for name, prefix in PAIRS.items():
        c = [e for e in chesscom if e["event"].startswith(name)]
        r = [e for e in regan if e["file"].startswith(prefix)]
        if len(c) != 1 or len(r) != 1:
            rejected.append((name, prefix, f"{len(c)} and {len(r)} candidates"))
        elif abs(c[0]["win_rate"] - r[0]["win"]) > 1.5:
            partial.append((c[0], r[0]))
            rejected.append((name, prefix, f"win rate {c[0]['win_rate']} vs {r[0]['win']:.0f}, games {c[0]['games']} vs {r[0]['games']}"))
        else:
            rows.append((c[0], r[0]))
    print(f"{len(regan)} rows read from Regan's list; {len(rows)} pairs kept, {len(rejected)} left out:")
    for x in rejected:
        print("  ", *x, sep=" | ")


    def spearman(a, b):
        return np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1]


    rng = np.random.default_rng(0)
    over = np.array([c["overperformance"] for c, _ in rows])
    strength = np.array([c["event_strength"] for c, _ in rows])
    t1 = np.array([c["t1"] for c, _ in rows])
    roi, match, moves = (np.array([r[k] for _, r in rows]) for k in ("roi", "match", "moves"))
    for name, a, b in [("overperformance vs Regan ROI", over, roi), ("raw Strength Score vs Regan ROI", strength, roi),
                       ("Chess.com T1 vs Regan's match rate", t1, match)]:
        boot = [np.corrcoef(a[i], b[i])[0, 1] for i in rng.integers(0, len(a), (4000, len(a)))]
        print(f"{name:<36} correlation {np.corrcoef(a, b)[0, 1]:.2f} (95% {np.percentile(boot, 2.5):.2f} to {np.percentile(boot, 97.5):.2f}), rank {spearman(a, b):.2f}")
    print(f"Regan's moves per event: {moves.mean():.0f}, or {(moves / [r['games'] for _, r in rows]).mean():.1f} per game")
    za = (over - over.mean()) / over.std(ddof=1)
    zb = (roi - 50) / 5
    print("\nLargest overperformances, in standard deviations (Chess.com | Regan):")
    for i in np.argsort(-over)[:6]:
        print(f"  {rows[i][0]['event']:<28} {za[i]:5.1f} | {zb[i]:5.1f}")
    print(f"\nAbove 2 sd: Chess.com {(za > 2).sum()}, Regan {(zb > 2).sum()}, both {((za > 2) & (zb > 2)).sum()} of {len(rows)}")

    every = rows + partial
    a, b = np.array([c["overperformance"] for c, _ in every]), np.array([r["roi"] for _, r in every])
    print(f"Adding the {len(partial)} events where the two used different sets of games: correlation {np.corrcoef(a, b)[0, 1]:.2f} (n={len(every)})")

    print("\nOnline events that Chess.com calls 'likely cheated' in 10 of 10 games and that are also in Regan's screening list:")
    for prefix, score in {"ChessComTitledTuesdayBlitz16June2020": 74.13, "ChessComTitledTuesdayG4Blitz11Aug2020": 77.04}.items():
        r = next(e for e in regan if e["file"].startswith(prefix))
        print(f"  {prefix}: Strength Score {score}, Regan ROI {r['roi']} = {(r['roi'] - 50) / 5:.1f} sd, {r['games']:.0f} games")
    print("All his Titled Tuesdays in Regan's list, summer 2020 (ROI):", sorted((e["roi"] for e in regan if "TitledTuesday" in e["file"]), reverse=True))
