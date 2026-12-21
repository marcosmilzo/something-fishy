# ML-based detectors (academic and open source)

## Iavich & Kevanishvili (2024), "Detecting Fair Play Violations in Chess Using Neural Networks"
IVUS 2024, CEUR-WS Vol-3885 paper 13. [PDF](https://ceur-ws.org/Vol-3885/paper13.pdf), read in full.
- Features: CPL from several engines (Stockfish, Leela), Maia-based deviation from typical human play and from the player's own style (individual Maia models), and move-time distribution.
- Data: **25,000 games** (2.5 GB) from FICS and ChessBase, "including the games of Grand Masters, Cheaters and personal games". Lichess was used only for Maia. **How cheater labels were obtained is not stated.**
- Model: described as conv + recurrent. The pseudo-code shown is a small dense Keras net on tabular features with a **random 75/25 split** (`train_test_split`, not player-disjoint).
- Reported: validation accuracy 0.98 for "distinguishing between human and computer-generated play".
- Stated limitation: centaur games (humans using engine help) were **excluded**.
- **Assessment:** this measures human vs pure-engine games, not realistic cheating. It reports no AUC/FPR, no player-disjoint split, and unclear labels. Useful only as confirmation that Maia + CPL + timing is a sensible feature set.
- Follow-up chapter, possibly the same line of work: "A Neural Network Approach to Chess Cheat Detection" (Springer, 2025). [link](https://link.springer.com/chapter/10.1007/978-3-031-84263-4_12). Paywalled, not read.

## Laarhoven & Ponukumati (2022), "Towards Transparent Cheat Detection in Online Chess: An Application of Human and Computer Decision-Making Preferences"
Computers and Games 2022, LNCS 13865, pp. 163–180. [Springer](https://link.springer.com/chapter/10.1007/978-3-031-34017-8_14). **Only the abstract was seen (via search).** It proposes transparent, rules-based indicators from large-scale statistics of human vs engine move preferences, arguing that cheaters are engine-assisted humans. Worth getting the full text: it's the closest prior work to our "human-vs-engine preference" framing.

## chesscheatdetector.com blog (Oct 2026), "Building a Chess Cheat Detector"
[link](https://chesscheatdetector.com/blog/building-a-chess-cheat-detector). Not peer reviewed; author not named.
- **Fully synthetic** data. Honest player = Maia-3 at their rating. Cheater = per-move coin with p ~ log-uniform 5–100% to play a Stockfish top-5 move within 0–50 cp.
- Game-level features from Stockfish depth 12, top-5 (match rates, CPL shares, critical-position top-move rate, splits by game state). Uses a "classical ML model".
- Player-level ROC-AUC 0.82 and PR-AUC 0.62 on 1,984 player-games. At a 50% score threshold it catches 57% of cheaters and flags 11% of honest players. Light cheating (≤25% of moves) is caught only 33% of the time.
- Self-reported issues: honest 2200–2600 players get flagged at 21.4% (no rating input), and there are no clocks. Evaluation on real closed accounts is listed as future work.
- **Lessons:** rating must be an input. Synthetic-only evaluation overstates usefulness. Use their generator as a template for our synthetic stress test.

## Other related work (not yet read)
- "Chess Rating Estimation from Moves and Clock Times Using a CNN-LSTM" (Springer, 2025). [link](https://link.springer.com/chapter/10.1007/978-3-031-86585-5_1). Rating from moves + clocks: a possible "performance vs rating" signal.
- McIlroy-Young et al., "Learning Models of Individual Behavior in Chess" (KDD 2022). [PDF](https://www.cs.toronto.edu/~ashton/pubs/maia-individual-kdd2022.pdf). Per-player Maia fine-tuning and stylometry. Could support a "this doesn't play like you" feature.
- Open-source projects that use Lichess data / flagged accounts (unreviewed code, self-reported numbers): [Tleukhanov/Fair_Play_Detector](https://github.com/Tleukhanov/Fair_Play_Detector) (XGBoost on engine-match features), [N-Herwede/chess-anti-cheat](https://github.com/N-Herwede/chess-anti-cheat), [torbet/blunder](https://github.com/torbet/blunder) (Stockfish + Maia features, synthetic games), [MGleason1/PGN-Spy](https://github.com/MGleason1/PGN-Spy) (engine-match stats tool), [Losmi7/chess-cheating-detection](https://github.com/Losmi7/chess-cheating-detection) (simulated labels).
