# Maia and Maia-2 (CSSLab): human move prediction

Sources: [Maia, arXiv 2006.01855](https://arxiv.org/abs/2006.01855) (KDD 2020), [Maia-2, arXiv 2409.20553](https://arxiv.org/abs/2409.20553) (NeurIPS 2024), [CSSLab/maia-chess](https://github.com/CSSLab/maia-chess), [CSSLab/maia2](https://github.com/CSSLab/maia2). Figures marked † came from a summarised part of the paper; re-check against the PDF.

| | Maia (v1) | Maia-2 |
|---|---|---|
| Authors | McIlroy-Young, Sen, Kleinberg, Anderson | Tang, Jiao, McIlroy-Young, Kleinberg, Sen, Anderson |
| Training data | Lichess 2016-01 → 2019-11, no bullet; 12M games per rating bin | Lichess **rapid** only, 2013-01 → 2023-11 (excl. 2019-12); ≈169M games† |
| Rating conditioning | 9 separate models, 1100–1900 in 100-pt bins | One model; **own and opponent** Elo as embeddings |
| Architecture | AlphaZero-style residual CNN, policy head, no search | ResNet + skill-aware attention, 23.3M params; board-only input (no history) |
| Top-1 move accuracy | ≈51–53% on own bin† (Stockfish d15: 41.1%, Leela best: 46.0%) | 53.25% avg on Maia-1 test set (Maia 1500: 51.39%) |
| How to run | lc0 + `maia-XXXX.pb.gz`, `go nodes 1` | `pip install maia2`; `inference_each(model, prepared, fen, elo_self, elo_oppo)` → move probabilities |
| Licence | GPL-3.0 | MIT (code + weights) |

The Maia-2 README recommends a newer Maia-3 (AGPL-3.0 weights) for new projects. **Not yet reviewed.**

## Relevance to us
- **Maia-2 is the better fit:** it gives P(move | position, own Elo, opponent Elo) for every legal move, so we can score the likelihood of the played move instead of a top-1 match. It also has a blitz model, which matches our data.
- Signal idea: a cheater's moves are *engine-likely but human-unlikely for their rating*. Per move: `log P_maia(move)` vs Stockfish CPL / top-k rank. Per game or player: aggregate and compare against a rating-band baseline.
- One matched move is weak evidence, since top-1 is only ~50% even for honest players. Evidence has to be aggregated over many moves and games and calibrated per rating band.
- Training-data contamination: Maia is trained on Lichess games that include undetected cheaters. The Maia paper calls the data "virtually entirely composed of genuine human games"; that is the authors' claim. We should check whether excluding marked accounts changes our features.
- Maia v1 drops the first 10 plies and moves under 30 s remaining clock. Apply comparable filters when using it as a feature.
- Neither paper evaluates cheat detection. **This is an open gap our project can fill.**
