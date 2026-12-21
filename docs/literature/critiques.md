# Limits and critiques of engine-based detection

## Barnes & Hernandez-Castro (2015)
"On the limits of engine analysis for cheating detection in chess", *Computers & Security* 48:58–73, DOI [10.1016/j.cose.2014.10.002](https://doi.org/10.1016/j.cose.2014.10.002). **Paywalled; not read. Everything below is second-hand.**
- Per [Chess-Brabo review (2015)](https://chess-brabo.blogspot.com/2015/04/automatic-detection-of-cheating.html): ~120k games analysed (from ChessBase + TWIC, up to 2013), Stockfish 3.0 multi-PV. They found no "water-proof method". **Multi-threaded engine analysis is not reproducible; only single-thread is.**
- Per [Oxera (2023)](https://www.oxera.com/insights/agenda/articles/computer-move-chess-cheaters-and-the-limits-of-algorithmic-detection/): applying a Regan-style test to pre-2005 games flagged "at least 92" players, when engine cheating was effectively impossible.
- Takeaway for us: run Stockfish **single-threaded with fixed depth/nodes** so features are reproducible. Measure false-positive rates on a "known clean" population.

## Oxera (2023), "Computer move? Chess cheaters and the limits of algorithmic detection"
[link](https://www.oxera.com/insights/agenda/articles/computer-move-chess-cheaters-and-the-limits-of-algorithmic-detection/)
- The threshold (e.g. z = 4.5) trades false positives against false negatives and is a "matter of judgement".
- Smart cheaters (selective use) push the flagged population towards innocents. Innocent outliers include prodigies, unusual preparation and good days.
- Cites Patria et al. (2021), an ML detector reported at only 52–57% out-of-sample, criticised for small data and for assuming banned players cheated on every move. **Primary source not found.**

## Keren (2026), "How Much Can a Few Engine Moves Help? Quantifying Limited Cheating in Chess"
[arXiv 2601.05386](https://arxiv.org/abs/2601.05386), IEEE CoG 2026. Read via arXiv HTML.
- Not a detection paper. It measures what *selective* cheating buys you: a 1500-level engine helped by a 3190-level engine for n moves per game, ~10⁶ games per setting.
- Average score 0.515 with no help. With **well-timed** help (threshold on the win/draw/loss gap between weak and strong move): n=1 → 0.656, n=2 → 0.762, n=3 → 0.838. Random timing gives much less (n=3 → 0.553).
- Interventions never fall in moves 1–5. They cluster at positions with a big gap between the "weak" and "strong" move, i.e. critical moments.
- **Implications for us:** (1) 1–3 engine moves per game is a realistic, highly effective cheating pattern that game-average CPL will barely move. (2) Detection should weight **critical positions** (big gap between the best move and what a human at that rating would play), which is exactly a Stockfish-vs-Maia disagreement feature. (3) The WDL-gap trigger is a good recipe for **synthetic selective cheaters**.
