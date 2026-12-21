# Ken Regan: Intrinsic Performance Rating (IPR) and statistical cheat tests

Sources (read 2026-12-21; text extracted from PDFs):
- [R&B] Regan & Biswas, "Psychometric Modeling of Decision Making Via Game Play" (IEEE CIG 2013). [PDF](https://cse.buffalo.edu/faculty/regan/papers/pdf/ReBiNF13.pdf)
- [OV] Regan, "Human Decision Making (At Chess) – Research Overview" (c. 2012). [PDF](https://cse.buffalo.edu/~regan/chess/ChessResearchOverview.pdf)
- [SL24] Regan, "Cheating Detection and Player Estimation", St. Louis Chess Conference talk, 25 Oct 2024. [PDF](https://cse.buffalo.edu/~regan/Talks/StLouisCCOct2024.pdf)
- Not read (host blocks automated access): Regan & Haworth, "Intrinsic Chess Ratings", AAAI-11. [accepted version](https://centaur.reading.ac.uk/19778/1/Intrinsic_Rating.pdf)

## Model
- Input: engine values for **every** legal move (multi-PV; [OV] mentions multi-PV 50). The model "knows nothing about chess" beyond these values [SL24].
- **Scaled difference** between best value v0 and move value vi: δ = |ln(1+v0) − ln(1+vi)| when they have the same sign (in pawns). This comes from an empirical logarithmic scaling law: humans perceive differences relative to how unbalanced the position is [OV, R&B].
- Move probabilities: p_i = p_0^α with α = exp((δ/s)^c), normalised so Σp_i = 1 [R&B eq. 6–7].
  - **s** = "sensitivity" (strategic judgement); **c** = "consistency" (avoiding big mistakes). [SL24] adds **h** ("heave"/nudge, inverse of depth of thinking).
- Fitted to games between players rated near Elo markers. R&B: 2006–09 classical events, Elo 2200–2700, engine Rybka 3 at depth 13. SL24: all in-person classical games 2010–19, markers 1025…2825.
- Moves excluded: turns 1–8, repetitions, and positions where either side is ahead by more than 300 cp [R&B].
- **IPR**: expected average error AE maps linearly to Elo: IPR = 3475 − 13896·AE_e [R&B, Rybka-3-specific].

## Cheat-test statistics
- **MM / best-choice frequency**: matches with the engine's top move. **AE / ASD**: aggregate (scaled) error vs the best move. **Ordinal-rank frequencies** f2, f3, … [R&B].
- Because the model gives p_t,i, it also gives the expected value **and variance** of each statistic: σ²_BC = Σ p_t,1(1 − p_t,1). The z-score is (actual − expected)/σ [R&B eq. 4–5].
- Moves aren't independent, so σ is inflated empirically: ×1.15 for MM and ×1.4 for AE [R&B]. [OV] says the projected intervals are accurate to within 15% (MM) and 40% (AE).
- The z → odds table [SL24]: 4σ ≈ 1 in 32k, 4.5σ ≈ 1 in 300k, 5σ ≈ 1 in 3.5M.
- **Base rates** [SL24]: prior probability of cheating is about 1 in 5,000–10,000 for in-person chess, but **1 in 50 to 1 in 200 for online** (higher for kids). Also warns about the look-elsewhere effect: how many people played that day, week or year. With physical evidence, z = 2.5 suffices (FIDE).
- "Safety" is validated on millions of randomised "Frankenstein players" so that z is ≈ normal under the null at all ratings [SL24].
- Sample size: robust fits from ~1,500–4,500 moves; the goal is 150–450 moves for one player in one event [OV].

## Limitations relevant to us
- Built for **classical OTB** chess with deep engine analysis. Move time is not used ("To-do: Use move-time information" [SL24]).
- Per-move probabilities depend only on engine values, not on the position's "human" features. Maia-style models capture exactly what this misses.
- Barnes & Hernandez-Castro reportedly found false positives when applying Regan-style tests to the pre-engine era (second-hand; see [critiques.md](critiques.md)).

## How we'll use it
Baseline (a): re-implement the s,c model on our Stockfish multi-PV output, fit s,c per Lichess rating band and time control, and compute per-player MM/ASD z-scores. Then compare it directly with the same z-test using **Maia-2/3 probabilities instead of the s,c model**.
