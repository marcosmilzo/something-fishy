# Literature review: chess cheating detection

Status: Phase 1 complete (2026-12-21). Per-source notes:
- [regan-ipr.md](regan-ipr.md): Regan's statistical model and z-tests
- [lichess-irwin-kaladin.md](lichess-irwin-kaladin.md): Lichess's production ML systems
- [maia.md](maia.md): human move models (Maia, Maia-2, Maia-3, Otter)
- [ml-detectors.md](ml-detectors.md): academic and open-source ML detectors
- [critiques.md](critiques.md): limits of engine analysis; selective cheating (Barnes & Hernandez-Castro, Oxera, Keren 2026)
- [chesscom-fair-play.md](chesscom-fair-play.md): what Chess.com discloses
- [lichess-data-and-labels.md](lichess-data-and-labels.md): data sources and the label problem
- [github-and-datasets.md](github-and-datasets.md): GitHub projects and public datasets
- [chessfraud.md](chessfraud.md): **ChessFraud**, real games with every engine hint logged (full paper still to read)
- [chessforensics.md](chessforensics.md): evidence added up move by move

## Landscape

| Approach | Signal | Labels | Validated how | Public metrics | Our use |
|---|---|---|---|---|---|
| Regan IPR / z-tests | Engine values → move probs via (s,c); MM/ASD z-scores | none (null model fitted on rated players) | Null-distribution "safety" on randomised players | Calibration ±15% (MM) / ±40% (AE) of projected σ | Baseline (a) |
| CPL / accuracy thresholds | Avg CPL, top-1 match | none | — | — | Baseline (b) |
| Irwin (Lichess, unmaintained) | Deep Stockfish PVs + move times → CNN + LSTM | account marks; optional filter by its own score | not public | none | Baseline (d) if feasible |
| Kaladin (Lichess) | Per-player timing, blur and rating tables → CNN; no engine evaluation | marks, 6 months before the mark date | not public | none | Timing / aggregate feature ideas |
| Chess.com | 100+ gameplay factors + stats + behaviour | internal | not public | 98% auto closures (Nov 2026), no FPR | Context only |
| Iavich & Kevanishvili 2024 | CPL (multi-engine) + Maia + timing → small NN | unclear; human vs engine games | random game split | 98% acc (human vs engine) | Confirms feature set; not a real benchmark |
| Laarhoven & Ponukumati 2022 | Human vs engine preference indicators (rules) | — | — | not seen | Closest framing; full text still needed |
| Synthetic-label detectors (blog, OSS) | Stockfish match/CPL stats → classic ML | simulated coin-flip cheaters | synthetic test | AUC ≈ 0.82 (synthetic) | Template for synthetic stress tests |
| **ChessFraud** (KDD 2026) | Human-aligned models (Maia-2, Allie) + Stockfish features | **real controlled-tournament ground truth** (505 games) + synthetic Lichess | real per-move logs | abstract: simple engine agreement is a strong baseline; tables still to read | **External ground-truth test set** |
| ChessForensics (2026) | Regan-style per-move likelihood ratios, mixture over assistance rates, per-band calibration | null from 3.4M games; 10 FIDE-sanctioned cases | held-out FPR, sanctioned cases | 87% TPR at 1% FPR (25% assistance, 4 games), self-reported | Statistical baseline to beat |
| Real-`tosViolation` OSS detectors | engine accuracy + timing → GBM | Lichess marks | player-disjoint | AUC ≈ 0.66–0.75 per game, 0.88 per player | Realistic expectation |
| Human move models (Maia-2/3, Otter) | P(move \| position, Elo[, history, clock]) | n/a | move prediction | 52–57% top-1 | **Core new feature** |

## What the literature agrees on
1. **Evidence must be aggregated and calibrated.** Single games or moves are weak. Regan works at hundreds to thousands of moves; even Maia only predicts about 50–57% of honest moves.
2. **Rating must be conditioned on.** Strong honest players look engine-like. The synthetic-detector blog flags 21% of honest 2200+ players without rating input, and Regan's model is entirely rating-indexed.
3. **Base rates dominate interpretation.** Regan estimates a prior of 1 in 50 to 1 in 200 for online cheating, versus 1 in 5–10k OTB. With look-elsewhere effects, thresholds need to be extreme, so we report **recall at very low FPR**, not accuracy.
4. **Selective cheating is the hard, realistic case.** Keren 2026 shows 1–3 well-timed engine moves raise a 1500 engine's score from 0.515 to 0.66–0.84. Game-average CPL will barely register this.

## Gaps this project can fill
1. **No peer-reviewed detector evaluated on large-scale, public, moderator-labelled online games** with player-disjoint splits. ChessFraud (KDD 2026) has real ground truth, but only 49 players in one time control. Open-source projects using `tosViolation` exist but aren't peer reviewed (see [github-and-datasets.md](github-and-datasets.md)). Combining both label sources is new.
2. **Human-move models as the null model.** Regan's null uses engine values only. Maia-2/3 give a learned, rating-conditioned human move distribution. Nobody has published a Regan-style z-test or an ML detector using Maia probabilities against real labels.
3. **Critical-moment features.** Keren's result suggests weighting positions where the engine's best move and the human-likely move diverge strongly. This is a Stockfish-vs-Maia disagreement signal that game averages wash out.
4. **Time.** Regan doesn't use time. Kaladin and Iavich use it, but opaquely or without validation. Clocks are in every Lichess game since 2017.

## Design decisions for Phases 2–5
- **Data window:** sample games from **Aug–Dec 2025**. That's after Maia-3's training window (ends Jul 2025), so its probabilities aren't inflated on test games, and old enough for ToS marks to have accumulated by now. Keep a Jan-2024 slice for Maia-2-only experiments.
- **Labels** (details in [lichess-data-and-labels.md](lichess-data-and-labels.md)): `POST /api/users` (≤300 ids, authenticated, ≤10k users / 10 min). Tiers: strong positive / weak positive (`tosViolation`) / negative / unknown (`disabled`). Treat the problem as **PU learning**. Record account age at game time.
- **Engine features:** Stockfish **single-threaded, fixed depth or nodes** for reproducibility (Barnes & Hernandez-Castro). Multi-PV ≥ 5 so the Regan model and ordinal ranks can be computed. Reuse Lichess `%eval` and the eval database where possible. **Second engine: lc0** on critical positions, so assistance from a non-Stockfish engine is visible; two-pass schedule and critical-position rules in `docs/engine-pipeline.md`.
- **Human features:** Maia-2 first (MIT, pip). Then Maia-3 (AGPL, best accuracy). Optionally Allie (used by ChessFraud) and Otter for clock-aware rapid.
- **External test:** ChessFraud full set (ground truth). Our model must transfer to it without training on it.
- **Ingest:** official `Lichess/standard-chess-games` Parquet via DuckDB instead of streaming PGN `.zst`.
- **Per-move features:** CPL, scaled error (Regan's log scaling), top-k rank, log P_maia(move), log P_maia(engine best), the gap between them (a "criticality" proxy), remaining clock, move time.
- **Baselines:** (a) Regan s,c model refit on Lichess per rating band and time control, using MM/ASD z-scores; (b) CPL / accuracy thresholds; (c) gradient boosting on per-player aggregates; (d) the same z-test with Maia instead of (s,c).
- **New model:** a per-move sequence model (small transformer/GRU) over a player's games, with rating input, aggregated to the player level. Plus a stacked ensemble.
- **Evaluation:** player-disjoint and time-split. ROC-AUC, PR-AUC, **recall at FPR ∈ {1%, 0.1%}**, and calibration by rating band, time control and account age. Also a synthetic **selective-cheating stress test** (Keren-style WDL-gap triggers, 1–3 moves per game) injected into clean games, to measure sensitivity where real labels are thin.

## Not reviewed (access or time limits)
- Regan & Haworth AAAI-11 full text: blocked host. We have the model from Regan & Biswas 2013 and the 2024 talk.
- Barnes & Hernandez-Castro 2015: paywalled. Only second-hand summaries.
- Laarhoven & Ponukumati 2022: only the abstract.
- "A Neural Network Approach to Chess Cheat Detection" (2025) and "Chess Rating Estimation from Moves and Clock Times Using a CNN-LSTM" (2025): paywalled.
- Patria et al. 2021: primary source not found.
- ChessFraud paper (KDD 2026): only the abstract and the authors' own documentation, see [chessfraud.md](chessfraud.md). **Next to read.**
If you can get PDFs of any of these (e.g. through a university library), drop them in and the notes can be completed.
