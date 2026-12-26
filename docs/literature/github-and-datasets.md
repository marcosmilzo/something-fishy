# GitHub and dataset survey (2026-12-21)

How it was done (all scripts saved, outputs in `data/analysis/`, not committed):
- `scripts/analysis/github_survey.py`: 12 GitHub repo searches → 94 unique repos (`github_repos.csv`). Most are cheating *tools* (bots, overlays, a shoe insole), not detection.
- `scripts/analysis/fetch_readmes.py` + `github_detection_repos.txt`: README, metadata and file list for 48 detection repos (`readmes/`, `detection_repos_meta.csv`).
- `scripts/analysis/find_analysed_datasets.py`: GitHub + Hugging Face search for pre-analysed game data (`github_datasets.csv`, `hf_datasets.csv`).
- `scripts/analysis/fetch_hf_cards.py`, `inspect_hf_rows.py`, `hf_parquet_schema.py`: dataset cards, sample rows and remote Parquet schemas.

All numbers below are **as self-reported in READMEs / dataset cards**; none have been reproduced yet.

## Datasets: labelled or pre-analysed

| Dataset | What it is | Labels | Analysis included | Use for us |
|---|---|---|---|---|
| **[ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud)** (`artemlepin/chess-fraud`, CC BY 4.0). Paper: Linich, Lepin et al., *KDD 2026 Datasets & Benchmarks*, [DOI 10.1145/3770855.3817587](https://doi.org/10.1145/3770855.3817587) | **Real controlled tournaments**: 49 consenting players, 505 games at 5+0 (1,010 player-games, 38.5k rows). Players could request Stockfish 15 hints (depth 12–18 per player) through a plugin; every hint and followed line was logged. | **Ground truth** per move (`is_cheating_move`) and per player-game (`is_cheating_player_game`, 40.3% positive; 24.4% of moves). Also `is_accused_by_opponent`. | Stockfish 17 d15 evals, CPL, normalised CPL, move time, clock, top moves of Stockfish d1/9/15, Maia-2 (2050), Allie (2500), Allie embeddings | **External ground-truth test set.** Small, one time control, hint-protocol cheating only, but the only real per-move labels we've found. |
| ChessFraud-Synth (same repo) | 12,000 player-games from public Lichess blitz, **March 2025**, rating-stratified (up to 2200), real usernames and game IDs | Synthetic: substitute the player's move with an engine/human-model move | Same evals plus Stockfish d1–15, Lc0 1/10/100 nodes, Maia-1/2, Allie moves and evals | Pretraining / synthetic benchmark; compare directly with the paper's numbers. |
| **[0x64RT/lichess_tosViolation_dataset](https://github.com/0x64RT/lichess_tosViolation_dataset)** | 343,031 games from the **May 2026** Lichess dump, filtered to games with `%eval` where at least one player was `tosViolation=true` in a 2 Jun 2026 snapshot (995 MB PGN) | `tosViolation` snapshot (1 month after the games: incomplete) | Lichess `%eval` (single line) + clocks | Quick-start positives. Biased: only `%eval` games, and the honest side is mostly opponents of flagged players. Labels should be re-checked now. |
| [Lichess/standard-chess-games](https://huggingface.co/datasets/Lichess/standard-chess-games) (official, CC0) | Every rated standard game as Parquet, partitioned by year/month (checked: 2025-08 present, ~1.4M rows per file) | none | `%eval` / `%clk` inside `movetext` (~6% of games have evals) | **Better ingest path than PGN streaming:** DuckDB can filter by month, event, Elo and `movetext LIKE '%[%eval%'` remotely. Keeps player names and game IDs for label lookup. |
| [mauricett/lichess_sf](https://huggingface.co/datasets/mauricett/lichess_sf) (CC0) | All 2023 games that had `%eval`, >100M games, compact format | none | per-position Stockfish score | Not usable for labels: **no player names, game IDs or clocks**. |
| [shermansiu/lichess_games](https://huggingface.co/datasets/shermansiu/lichess_games) (CC0, "UniMaia") | Lichess Parquet shards by month × Elo bin | none | `%eval` + clocks kept | Players **pseudonymised**, so can't be linked to account status. |
| [avewright/chess-positions-lichess-sf](https://huggingface.co/datasets/avewright/chess-positions-lichess-sf) | 885M positions | none | Lichess eval DB (depth up to ~48) | Positions only (empty `game_id`); same coverage problem as the eval DB. |
| Kaggle "Spotting Cheaters" `Games.csv` (via Fair_Play_Detector README) | Maia-vs-Stockfish bot games | synthetic | — | Not real players or clocks; skip. |

**Conclusion on "already analysed games":** nobody has published full multi-PV engine analysis of a large, linkable Lichess game sample. Datasets with evals either (a) use the biased `%eval` subset with a single line, or (b) strip identities. **ChessFraud is the exception**: small, but labelled with ground truth and pre-analysed.

## Detection projects worth knowing

| Repo | Approach | Labels | Reported results | Notes |
|---|---|---|---|---|
| [mlab-1/ChessForensics](https://github.com/mlab-1/ChessForensics) ([site](https://chessforensics.org)) | Regan-style Bayesian: per-band logistic model of P(honest player matches engine top-1 \| position features), per-move likelihood ratios mixed over assistance rates {10, 25, 50, 100%}, per-band null calibration, multi-game aggregation. Stockfish multi-pass (d4/12/22, MultiPV 3–5). | Null fitted on 3.4M Lichess rapid/classical + TWIC games; validated on held-out games, Chess.com samples, 10 FIDE-sanctioned cheaters | Held-out FPR 0.97% at 5% posterior; 10/10 sanctioned cases positive; at 25% assistance, 4 games, 1% FPR: 87% TPR vs 64% for a Regan-style baseline | **Strongest statistical baseline found.** Has a pre-registration and `paper/paper.pdf` (Nov 2026) in the repo. Read the paper next. |
| [ZukaKevanishvili/selieri](https://github.com/ZukaKevanishvili/selieri) | BiLSTM over per-move features: Stockfish d20 (rank, CPL, win-prob, sharpness…) + Lc0/Maia d20, per-move and per-game heads; influence functions | **Simulated games** (`raw data.py`) | Game AUC 0.986–0.995; Maia adds ~+0.005 | Code by the CEUR paper's co-author. Useful "Cheater Zone" idea (low Stockfish rank, high Maia rank = engine-like but unhuman). Synthetic labels inflate AUC. |
| [MaksymSakundiak/chess-anti-cheat](https://github.com/MaksymSakundiak/chess-anti-cheat) | Features over rated rapid games; player score = mean over games | **Real**: Lichess-marked accounts; 2,526 players (1,182 flagged / 1,344 honest), 140k games | AUC 0.75 per game, **0.88 per player**; flags 9% of honest players, catches 67% of cheaters | Closest to our setup. Confirms "judge accounts, not games". |
| [vivekr00697/chess_cheat_detection](https://github.com/vivekr00697/chess_cheat_detection) | Single-game accuracy + timing features on the 0x64RT dataset | **Real** `tosViolation`; closed accounts dropped | ROC-AUC ≈ 0.66–0.71 | Documents the sampling bias of flagged-games-only data. |
| [TotoPalacios/chess-fraud-detection](https://github.com/TotoPalacios/chess-fraud-detection) | Stockfish + decision-time features, self-baseline (player vs own history), matched cohorts | Real `tosViolation` (they include disabled accounts) | not summarised | Good label caveats section; collects opponents in batches of 300. |
| [torbet/blunder](https://github.com/torbet/blunder) | Stockfish + Maia features, per-move assistance probability | Synthetic selective cheaters | — | Clean modern pipeline (uv workspace); synthetic generator worth reusing. |
| [artem-lepin-ml/chess-cheat-detector](https://github.com/artem-lepin-ml/chess-cheat-detector) | Linear probe on Allie move embeddings | Synthetic train, ChessFraud test | F1-oriented | By a ChessFraud author; points to **Allie** ([ippolito-cmu/allie](https://github.com/ippolito-cmu/allie)) as another human-aligned model. |
| [lichess-org/irwin](https://github.com/lichess-org/irwin), [kaladin](https://github.com/lichess-org/kaladin), [MGleason1/PGN-Spy](https://github.com/MGleason1/PGN-Spy), [NinjadenMu/chess_cheating_detection](https://github.com/NinjadenMu/chess_cheating_detection) (Regan reproduction) | — | — | — | Reference implementations. |
| Others (≈30 repos) | Mostly student projects: CPL/accuracy features + RF/XGBoost/NN, Stockfish-vs-human or simulated labels, 88–98% accuracy | synthetic or human-vs-engine | not comparable | Pattern: high accuracy on easy synthetic tasks, AUC 0.66–0.75 per game on real labels. |

## What this changes for our project
1. **Evaluation:** add ChessFraud as an external ground-truth test set alongside our `tosViolation` labels. It's the only way to show that we detect real engine use, not just whatever the moderators mark.
2. **Baselines:** add ChessForensics (claimed to beat a Regan-style baseline) and the ChessFraud paper's models as baselines to beat. Read both papers first.
3. **Expectations:** on real labels, single-game AUC is about 0.66–0.75 and player-level about 0.88 (MaksymSakundiak). Player-level aggregation matters more than model choice.
4. **Ingest:** switch to the official Hugging Face Parquet (`Lichess/standard-chess-games`) with DuckDB filtering instead of streaming PGN `.zst`.
5. **Human models:** add **Allie** to the candidates (Maia-2, Maia-3, Otter).
6. **No shortcut on engine analysis:** no large, linkable, multi-PV analysed Lichess dataset exists, so our own Stockfish pass (plus ChessFraud's precomputed features) stays necessary.

## Download sizes (measured 2026-12-21, `scripts/analysis/external_sizes.py`)
The three small sources were downloaded on 2026-12-21 into `data/external/` (gitignored) with
`uv run python scripts/download/external_sources.py` (repos shallow-cloned at a recorded commit, the 0x64RT PGN SHA-256-verified).
The two Hugging Face datasets are not downloaded.

| Source | Size | Note |
|---|---|---|
| mlab-1/ChessForensics | ~4 MB | code, cached results, `paper/paper.pdf` (1.2 MB) |
| MaksymSakundiak/chess-anti-cheat | ~2 MB | code + player lists (`fetched_players.json`); its games come from its own ~4 h API download |
| 0x64RT/lichess_tosViolation_dataset | 0.99 GB | one PGN via Git LFS (994,875,835 bytes, matches its README) |
| mauricett/lichess_sf | 99.2 GB | `fen/2023` 91.3 GB + `pgn/2023` 7.9 GB. Larger than this Mac's free space (~79 GB): stream from HF or use on a cloud machine |
| shermansiu/lichess_games | 2,667 GB (370,687 files) | grows by year: 2013 ~1 GB → 2023 633 GB. Never download whole; only targeted months/Elo shards if ever needed |

## Allie, the third human model (read 2026-12-26, `allie_look.py`; security check in `docs/security.md`)
[y0mingzhang/allie](https://github.com/y0mingzhang/allie), MIT. Predicts the move a person will make from the whole game, both ratings and **the clocks**, and also how long he will think. Bullet to classical.
- **Version 2.2 (December 2026):** weights 736 MB, runs on a CPU. ChessFraud used the first version (2024).
- **The authors' own test** (80,000 Lichess blitz positions, July 2026): the most likely move is the one played in 60.4% of cases, Maia-3 58.8%, first Allie 57.1%.
- **For a fair test:** it trained on every Lichess month from May 2017 to August 2026 except July 2026, so our November 2025 sample does not count. ChessFraud was not played on Lichess.

## Similar tools on Hugging Face (2026-12-26, `huggingface_chess.py`, `huggingface_cards.py`)
Search by name: 379 models, 407 datasets and 270 demos about chess. Descriptions read for the 19 closest; numbers are the authors' own.

| What | Size | Use for us |
|---|---:|---|
| [Maia3-23M-ponder](https://huggingface.co/UofTCSSLab/Maia3-23M-ponder) | 109 MB | **Downloaded and tested:** Maia-3 that sees time control and clock and foresees thinking time (`docs/allie-test.md`) |
| [Maia3-79M](https://huggingface.co/UofTCSSLab/Maia3-79M) | 316 MB | Larger Maia-3. The family reaches 57.1% on the authors' test |
| [allie-2.2-data](https://huggingface.co/datasets/yimingzhang/allie-2.2-data) (CC0) | 536 MB | Ready test games of July 2026, the month Allie did not train on: a fair Lichess test |
| [Maia4All](https://huggingface.co/datasets/lilvjosephtang/maia4all) (GPL-3.0) | 2.7 GB, **about 136 MB needed** | Learns one player's style from few games: fits "compare with his own past". Details below |
| [maia3-training-data](https://huggingface.co/datasets/mcmcmcmc/maia3-training-data) (CC0) | 73 GB | Only for training our own network: not needed |
| [Allie 2.1](https://huggingface.co/yimingzhang/allie-2.1) | 18.4 GB | Larger, and by its authors' account worse than 2.2: skip |
| [human-chess-mlx](https://huggingface.co/sruly/human-chess-mlx) (AGPL-3.0) | 29 MB | Finds 31% of the moves: far behind |

**Cheating detectors:** only three demos by one author ([1](https://huggingface.co/spaces/Lamtay111/chesscheat), [2](https://huggingface.co/spaces/Lamtay111/chesscheatingdetect), [3](https://huggingface.co/spaces/Lamtay1111/CHess_cheat1)): boosted trees on about 12,800 games, accuracy 88% and 77%. No false positive rate and no word on where the labels come from, so not comparable. CheatBench is about AI models cheating at chess, not people. The best public data on real cheating remains ChessFraud.

### Maia4All, the light version (`maia4all_look.py`)
- **How it works:** the network stays as it is; each player gets 128 numbers that describe his style, started from the most similar of 1,100 known players and then adjusted to his own games.
- **What we need:** the network (94 MB) and the part that finds similar players (42 MB). The rest is training data (2.2 GB), the authors' test players and older versions. Their last step mixes in the plain Maia-2 of 2022 (280 MB more); without it the published numbers are not reached exactly.
- **Gain, their test:** with 800 of a player's own moves (about 25 games) the exact move goes from 52.2% to 53.5%, with 20,000 moves to 54.2%. It is built on Maia-2, so in level it stays behind Maia-3 and Allie: the idea matters more than the model.
- **For us:** ChessFraud has about 20 games per player, partly with help: too few. It needs older games of the same players.
- **Alternatives:** [chess-personalization](https://huggingface.co/bobren/chess-personalization) (506 MB, Apache-2.0) calls its own personal part experimental and advises against decisions about individuals; [personalized-chess-pretrained](https://huggingface.co/datasets/etaishi/personalized-chess-pretrained) (24 MB) finds 31% of the moves.
