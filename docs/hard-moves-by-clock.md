# Do people find hard moves more often with more time left? (2026-12-25)

**Easier only moves:** people miss them more often when short of time. **Hard only moves:** no clear effect, but the sample cannot rule out one of the same size.
So we have not shown that hard and easier moves behave differently.

**Strong honest players look suspicious to all three models:** players rated 2000+ find only moves 9 to 17 points more often than the models expect in rapid.

Measured here on November 2025 Lichess games, later than the training data of Maia-1, Maia-2 and Otter:
20,000 rapid games (main set) and 10,000 blitz games. No model is treated as the default.

- **Only move:** the best move is at least 10 win-probability points ahead of the second (Stockfish, 60,000 nodes).
- **Hard:** Maia-1 and Maia-2, which don't know the clock, give it under 30% on average.
- **Clock left:** the player's clock *before* the move.
- **Adjusted:** the find rate if every clock group had the same mix of positions. The logistic regression uses Maia-1 and
  Maia-2 probability, both ratings, engine gap and evaluation, move number, legal moves, pieces, check, capture,
  recapture, base time and increment. Ranges are 95% intervals from resampling whole games.

## Rapid: 12,123 only moves, 2,135 of them hard

Hard only moves:

| Clock left | n | Really found | Maia-1 | Maia-2 | Otter | Adjusted difference from most time (points) |
|---|---:|---:|---:|---:|---:|---|
| under 10% | 468 | 31.0% | 11.0% | 15.6% | 20.5% | −4.9 (−12.1 to +2.0) |
| 10–30% | 516 | 32.8% | 12.8% | 16.6% | 23.1% | −1.4 (−7.6 to +5.3) |
| 30–60% | 595 | 30.9% | 13.1% | 16.8% | 22.7% | −1.5 (−6.9 to +4.1) |
| over 60% | 556 | 29.0% | 12.1% | 16.1% | 20.0% | reference |

In seconds, adjusted difference from having over 3 minutes:

| Clock left | Hard (n) | Hard | Easier (n) | Easier |
|---|---:|---|---:|---|
| under 10 s | 43 | too few | 236 | **−10.6 (−16.2 to −4.9)** |
| 10–30 s | 164 | −2.2 (−9.7 to +4.2) | 765 | **−8.1 (−11.5 to −4.8)** |
| 30–60 s | 248 | −2.1 (−8.4 to +4.1) | 1,089 | **−4.0 (−6.3 to −1.4)** |
| 1–3 min | 519 | −1.6 (−6.6 to +3.5) | 2,369 | +0.2 (−1.6 to +2.1) |

## Blitz: 7,344 only moves, 1,267 of them hard

Blitz is outside Otter's training. Maia-2 uses its blitz weights here. Adjusted difference from over 3 minutes:

| Clock left | Hard (n) | Hard | Easier (n) | Easier |
|---|---:|---|---:|---|
| under 10 s | 116 | −0.2 (−14.3 to +13.5) | 560 | **−7.3 (−11.6 to −2.1)** |
| 10–30 s | 239 | −1.0 (−11.6 to +8.8) | 1,071 | −3.6 (−7.4 to +1.2) |
| 30–60 s | 203 | +1.6 (−10.0 to +14.1) | 980 | +1.2 (−2.5 to +5.1) |
| 1–3 min | 570 | +1.2 (−8.4 to +9.7) | 2,721 | +1.4 (−1.8 to +5.0) |

The hard-move result also holds with difficulty taken from Otter at a fixed clock, with "hard" defined by all three
models, without increment, and in middlegames only: every interval includes zero.

## How far the models underestimate people

All only moves, really found minus expected, in points. Oversampled clock groups are weighted back to their natural share.

| Group | Rapid: Maia-1 | Maia-2 | Otter | Blitz: Maia-1 | Maia-2 | Otter |
|---|---:|---:|---:|---:|---:|---:|
| **All** | +8.7 | +4.4 | +2.5 | +7.8 | +4.1 | +2.4 |
| Clock under 10% | +8.5 | +2.7 | +2.7 | +4.8 | +0.5 | +0.2 |
| Clock 10–30% | +12.4 | +6.5 | +4.4 | +8.4 | +4.8 | +2.1 |
| Clock 30–60% | +11.9 | +7.2 | +4.6 | +9.5 | +6.2 | +3.0 |
| Clock over 60% | +7.7 | +3.6 | +1.8 | +7.3 | +3.5 | +2.3 |
| Rated under 1200 | +0.3 | −2.3 | **−3.7** | +5.4 | +2.5 | +1.8 |
| 1200–1499 | +7.2 | +2.4 | +1.6 | +6.2 | +2.2 | +1.6 |
| 1500–1799 | +11.3 | +6.4 | +4.4 | +7.5 | +3.4 | +1.3 |
| 1800–1999 | +11.7 | +7.0 | +3.9 | +7.4 | +4.0 | +1.5 |
| 2000+ | **+16.8** | **+12.4** | **+8.8** | **+12.3** | **+8.9** | **+6.5** |

- The gap is largest for strong players. For rapid players under 1200, Otter overestimates instead.
- It sits in the moves the models call unlikely. Where the Maias say 0–10%, rapid players find 19.9%; Otter is still
  9.9 points too low there. Where they say 90% or more, all three are within 1.4 points.
- The intervals (about ±1 point for "All", ±2–3 by rating) are in `data/analysis/hard_moves/*/report.md`.

**Bots, found later:** the samples contain declared computer accounts (99 of the 1,461 rapid moves at 2000+, 18 of 1,509 in blitz). Without them the 2000+ gaps are
+16.4 / +11.9 / +8.2 in rapid and +12.2 / +8.7 / +6.3 in blitz (`hard_moves_bots.py`). The conclusion holds. The tables here still include them, and the clock tables were not redone.
**Maia-3, tested later,** has smaller gaps at 2000+: +5.1 in rapid and +2.8 in blitz ([otter-test.md](otter-test.md)).

## Independent check
`hard_moves_check.py` shares no analysis code with the main script.
- The model gaps come out identical (all, and 2000+, in both speeds).
- Simple matching instead of regression, under 60 s against over 3 min, rapid: hard −2.9 points (−8.8 to +3.0), easier −4.8 (−6.8 to −2.9).
  Blitz: hard −4.0 (−10.9 to +7.5), easier −3.2 (−6.6 to −0.5).
- Searching 300 random rapid positions with 1,000,000 nodes: same best move in 98% of the hard and 99% of the easier ones;
  still 10+ points ahead in 81% and 89%, still 5+ in 94% and 97%. The rest are borderline, not wrong.

## Limits
- "Not detected" is not "no effect": the hard-move intervals still allow a drop of about 8–12 points in rapid, more in blitz.
- This compares different players, not the same player with more or less time. Those who run low may differ in ways we don't measure.
- "Hard" is chosen by low Maia probability, so the Maias look worst in the hard table by construction. Judge the
  underestimate on the table of all only moves.
- Undetected cheaters may be in the sample. They would raise the real find rates, possibly more for strong players.
- A quick 3,000-node screen came first, so only moves that need a deep search to see are missing.
- Few hard cases exist under 10 seconds in rapid (43).
- One month and one site, with 600+0 making up most of the rapid games.

## Reproduce
```bash
uv run python scripts/sample_lichess.py --month 2025-11 --n 20000 --speeds rapid
uv run python scripts/sample_lichess.py --month 2025-11 --n 10000 --speeds blitz
./scripts/analysis/run_hard_moves.sh   # about 40 minutes; reports in data/analysis/hard_moves/{rapid,blitz}/report.md
```
Code: `scripts/analysis/hard_moves_by_clock.py` (method), `hard_moves_check.py` (check), `run_hard_moves.sh` (full run), `maia2_predict.py` (Maia-2, now also blitz).
