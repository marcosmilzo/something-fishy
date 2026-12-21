# Ken Regan: Intrinsic Performance Rating (IPR)

Status: **stub**. The full texts are not read yet; everything below comes from search snippets and must be verified.

Primary sources to read:
- Regan & Haworth, "Intrinsic Chess Ratings", AAAI-11 (2011). [accepted version, Reading CentAUR](https://centaur.reading.ac.uk/19778/1/Intrinsic_Rating.pdf)
- Regan & Biswas, "Psychometric Modeling of Decision Making Via Game Play" (2013). [PDF](https://cse.buffalo.edu/faculty/regan/papers/pdf/ReBiNF13.pdf)
- Research overview / prospectus: [overview](https://cse.buffalo.edu/~regan/chess/ChessResearchOverview.pdf), [prospectus](https://cse.buffalo.edu/~regan/chess/ChessResearchProspectus.pdf)
- Recent talks: [St Louis Oct 2024](https://cse.buffalo.edu/~regan/Talks/StLouisCCOct2024.pdf), [Aug 2025](https://cse.buffalo.edu/~regan/Talks/SpectroscopyAug2025np.pdf)

Unverified summary to check:
- The model assigns each legal move a probability from engine evaluations, with player-skill parameters fitted on reference games. The fitted parameters map to an Elo-scale "IPR".
- Suspicion arises when a player's move-matching / average-error stats over a set of games are significantly above what the model expects for their rating. This is expressed as a z-score, with talks citing a standalone threshold of around z ≥ 4.5–5.
- It is designed for over-the-board events (FIDE) with many moves per player. That's relevant: our setting is online blitz with much noisier, shorter games.

Relevance: this is the canonical statistical baseline (baseline (a) in the plan). Its explicit probabilistic move model is directly comparable to replacing engine-derived probabilities with Maia-2's human probabilities.
