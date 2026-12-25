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

## Maia-3 (Chessformer), 2026
Sources: [CSSLab/maia3](https://github.com/CSSLab/maia3); Monroe, Eilender, Chalmers, Tang, Anderson, "Chessformer: A Unified Architecture for Chess Modeling", ICLR 2026, [arXiv 2605.19091](https://arxiv.org/abs/2605.19091).
- Encoder-only transformer over 64 square tokens, **with move history**. Two rating "soft embeddings" (own + opponent), interpolated between learned weak (0) and strong (5000) anchors, so rating is **continuous**.
- Training data: Lichess **blitz**, Jan 2023 – Jul 2025, resampled to balance skill levels.
- Top-1 accuracy on the same blitz test set (884k positions): Maia-3-79M **57.1%**, 23M 56.6%, 5M 55.4%; Maia-2 52.0%.
- Runs as a UCI engine (`maia3-uci --model maia3-23m --elo …`) or from Python; weights on Hugging Face.
- **Licence: AGPL-3.0, weights included.** Fine for research. Distributing a derived service would trigger copyleft.
- **Caution for us:** its training window (2023–2025 blitz) overlaps the months we'd sample. Evaluating on games the model was trained on inflates "human-likeness" for those exact games. **Use test months outside 2023-01..2025-07** (e.g. late 2025) or use Maia-2 for those months.

- **Tested here:** better than Otter and Maia-2 on 20,000 rapid moves, see [otter-test.md](../otter-test.md).

## Otter (2026)
Kumar S, "Otter: A Time-Aware, History-Conditioned Human Chess AI", [arXiv 2608.05206](https://arxiv.org/abs/2608.05206) (preprint). Code: [PeargentLabs/otter-chess](https://github.com/PeargentLabs/otter-chess) (MIT, code and weights). Our own test: [otter-test.md](../otter-test.md).
- Conditions on **remaining clock** (both players, as a fraction of base time), increment, time-control bucket, the last 20 moves and both Elos. 15.3M params, trained on 117M Lichess **rapid** 2024 games.
- 55.23% top-1 / 90.95% top-5 on Feb 2025 rapid. The comparison with Maia-2 is not controlled.
- It doesn't predict move *time*, but it's the only human model here that knows about time pressure. That matters because cheaters' engine-quality moves under low clock are especially unhuman.

## Relevance to us
- **Model choice:** Maia-3 is the most accurate and handles continuous ratings plus history (blitz). Maia-2 has rapid + blitz models and an MIT licence. Otter adds clock awareness (rapid). Plan: start with Maia-2 (pip, MIT, easy), then add Maia-3 as a feature and compare.
- Maia-2 and Maia-3 both give P(move | position, own Elo, opponent Elo) for every legal move, so we can score the likelihood of the played move instead of a top-1 match. The Maia-2 README offers `rapid` and `blitz` weights, though the paper describes rapid-only training.
- **Train/test overlap:** Maia-2 trained on 2013-01..2023-11 and Maia-3 on 2023-01..2025-07. Evaluation games should come from **after July 2025** (e.g. Aug–Dec 2025). That is still old enough for ToS marks to have accumulated.
- Signal idea: a cheater's moves are *engine-likely but human-unlikely for their rating*. Per move: `log P_maia(move)` vs Stockfish CPL / top-k rank. Per game or player: aggregate and compare against a rating-band baseline.
- One matched move is weak evidence, since top-1 is only ~50% even for honest players. Evidence has to be aggregated over many moves and games and calibrated per rating band.
- Training-data contamination: Maia is trained on Lichess games that include undetected cheaters. The Maia paper calls the data "virtually entirely composed of genuine human games"; that is the authors' claim. We should check whether excluding marked accounts changes our features.
- Maia v1 drops the first 10 plies and moves under 30 s remaining clock. Apply comparable filters when using it as a feature.
- None of the Maia/Otter papers evaluates cheat detection. **This is an open gap our project can fill.**
