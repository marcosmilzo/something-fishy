# Review synthesis (work in progress)

| Approach | Signal | Labels | Public metrics | Our use |
|---|---|---|---|---|
| Regan IPR | Engine-based move probabilities vs rating; z-score | none needed (statistical) | yes, in papers (to read) | Baseline (a) |
| CPL / accuracy thresholds | Avg centipawn loss, top-1 match | none | n/a | Baseline (b) |
| Irwin (Lichess) | Deep Stockfish PVs → TF net | moderator marks (implied) | none | Baseline (d), if feasible |
| Kaladin (Lichess) | Per-player insights (time, material, blur…) → CNN | marks, filtered by mark date | none | Feature ideas (timing) |
| Maia / Maia-2 | P(move \| position, Elo) | n/a (move prediction) | move accuracy ~51–53% | **Core new feature** |
| Synthetic-label ML projects | game stats → RF etc. | simulated engine moves | high, but synthetic | Synthetic positives for pretraining / stress tests |

## Gaps we can fill
1. No public study uses **human-move models (Maia-2) as a cheat-detection signal** against real moderator labels.
2. No public benchmark of real labelled online games with player-disjoint splits and low-FPR metrics.
3. Selective cheating (a few engine moves per game) is the hard case. Combine real labels with synthetic selective-cheating injections to measure sensitivity.

## Early recommendations
- Labels: use tiers from [lichess-data-and-labels.md](lichess-data-and-labels.md). Pull games from an *older* month (e.g. 2023) so marks have had time to accumulate. Treat closed accounts as unknown.
- Features: Stockfish CPL/top-k + **Maia-2 blitz/rapid log-probability of the played move** + clock-based timing. Use the Lichess eval DB / embedded `%eval` to cut engine cost.
- Evaluation: player-level aggregation, player-disjoint splits, recall at FPR ≤ 0.1%.

## Still to do
Read the Regan papers, Barnes & Hernandez-Castro, arXiv 2601.05386, Maia-3, and Chess.com fair-play material. Fill in metrics. Confirm Lichess API rate limits and the dump licence.
