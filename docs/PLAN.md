> **Original plan, approved 2026-12-21, kept unedited below as history.** What changed since:
> - The project and repo are now `something-fishy` (was `chess-cheat-detection`), and the package is `fishy` (was `ccd`).
> - lc0 was added as a second engine, with a two-pass analysis: see [engine-pipeline.md](engine-pipeline.md).
> - Phase status is in the [README](../README.md); current work is in [NEXT.md](NEXT.md).

# Chess cheating detection — research project plan

## Context
A research project to review existing chess cheating-detection approaches (statistical, engine-based and AI models such as Maia), build a labelled dataset of cheating and clean games, and try a new model or an ensemble that beats the baselines. Deliverables: **literature review**, **reproducible labelled dataset pipeline**, **model + benchmark**. Compute: start small on this MacBook, move big runs to cheap cloud GPUs later. Code lives in a new **private GitHub repo** under `marcosmilzo` (gh CLI already authenticated with `repo` scope).

## Stack (recommended)
- Python 3.12 managed with `uv`; `python-chess` (PGN parsing, engine UCI), `zstandard` (Lichess `.pgn.zst` streaming), `polars` + `duckdb` + Parquet (game/move tables), `scikit-learn` / `lightgbm` (baselines), `pytorch` (MPS on Mac, CUDA in the cloud), Jupyter for exploration.
- Engines: Stockfish (`brew install stockfish`), `lc0` + Maia / Maia-2 weights for human-likelihood features.
- Literature notes in Markdown under `docs/`; experiment configs in YAML so cloud runs reproduce local ones.

## Repo layout
```
chess-cheat-detection/
  README.md, pyproject.toml, .gitignore (data/, models/, *.zst)
  docs/literature/        one note per paper/system + review.md synthesis
  docs/data.md            dataset card: sources, label definition, known noise
  src/ccd/
    ingest/   lichess_dump.py (stream + filter monthly dumps), lichess_api.py (account status lookups)
    label/    build_labels.py (join games ↔ account status, label rules)
    features/ engine.py (Stockfish CPL/accuracy, top-k match), maia.py (move probability under Maia at player's rating), timing.py (%clk move-time features)
    models/   baselines.py, sequence.py (per-move neural model), ensemble.py
    eval/     metrics.py (ROC-AUC, PR-AUC, precision at low FPR, per-rating-band calibration)
  configs/, notebooks/, scripts/, tests/
```
Data and model weights stay out of git (`data/`, `models/` ignored); scripts download them.

## Phases

### 0. Setup
- `gh repo create marcosmilzo/chess-cheat-detection --private`, scaffold above, initial commit + push.
- Install Stockfish/lc0, download Maia weights; smoke-test on a handful of games.

### 1. Literature & systems review → `docs/literature/`
Cover at minimum (verify every claim against primary sources as we go):
- Statistical/engine approaches: Ken Regan's Intrinsic Performance Rating / move-matching model; centipawn-loss and accuracy-based methods.
- Lichess open-source systems: **Irwin** (neural net on engine features) and **Kaladin** (newer insights-based model), both in `lichess-org` on GitHub.
- Human-move models: **Maia / Maia-2** (CSSLab), as a "how human is this move at this rating" signal.
- Academic papers on ML cheat detection (sequence models, timing/behavioural features, transformer approaches), and any public datasets they used.
- Chess.com's published fair-play material (methods aren't public; note what is).
Output: one note per source + a synthesis comparing features, labels, data, reported metrics and weaknesses.

### 2. Labelled data → `docs/data.md`, `src/ccd/ingest`, `src/ccd/label`
- **Games**: Lichess open database (database.lichess.org), monthly PGN dumps with clock times and, for a subset, embedded engine evals. Start with one month, rated blitz/rapid, filtered to a manageable sample.
- **Labels**: Lichess doesn't publish per-game cheat labels. Plan: collect usernames from the sampled games and query the Lichess users API in batches (respecting rate limits) for account status: the `tosViolation` flag for marked accounts, plus closed/disabled status. **Positive** = game by an account later marked; **negative** = long-standing unmarked accounts.
- **Label noise is a first-class topic**: a ToS mark covers more than engine use (sandbagging, boosting), a marked account didn't necessarily cheat in every game, and some cheaters are never caught. Mitigations: restrict positives to games near the mark date / where engine signals are elevated, treat it as positive-unlabelled learning, and report results by confidence tier. Document all of it in the dataset card.
- Check for existing public labelled sets surfaced by the lit review (e.g. from Irwin/Kaladin work or papers) as extra or validation data.

### 3. Features & baselines
- Per move: Stockfish eval/CPL, best-move & top-k match, position complexity, Maia probability of the played move at the player's rating, Maia-vs-engine disagreement, move time from `%clk`.
- Per game / per player aggregates.
- Baselines: (a) Regan-style move-matching score, (b) CPL/accuracy threshold, (c) gradient-boosted model on aggregates, (d) Irwin-style re-implementation if feasible.

### 4. New model / ensemble
- Sequence model over per-move feature vectors (small transformer or GRU), trained locally on MPS on the sample.
- Ensemble: stack the baselines + sequence model; compare against each single model.
- Move to a cheap cloud GPU only when the dataset outgrows the Mac. Shortlist options (e.g. spot/community GPU marketplaces) when we get there; engine analysis is CPU-bound, so cheap many-core CPU VMs may matter more than GPUs.

### 5. Benchmark
- Fixed train/val/test splits **by player** (no player leaks across splits) and by time.
- Metrics: ROC-AUC, PR-AUC, recall at very low false-positive rates (false accusations are the costly error), calibration per rating band and time control.
- Results table + short write-up in `docs/results.md`.

## Verification
- Phase 0: `gh repo view` shows the private repo; `uv run pytest` passes smoke tests; Stockfish and Maia each analyse a sample PGN.
- Phase 2: the dataset card's counts match a DuckDB query over the Parquet output; we hand-check a sample of positives and negatives on lichess.org.
- Phases 3–5: unit tests for feature extraction on known positions; the benchmark script reproduces the results table from a clean checkout plus the download scripts.

## First working session (after approval)
Phase 0 setup + start the literature review, in parallel with downloading one Lichess monthly dump sample.
