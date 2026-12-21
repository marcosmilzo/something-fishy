# Fast, low-cost tools for chess data (survey + local benchmark, 2026-12-21)

Question: which tools let us process and analyse chess games as fast and cheaply as possible?
Short answer: **parsing is cheap, engine analysis is the cost**. Spend effort on how Stockfish
is run (limits, MultiPV, parallelism, which positions get deep analysis), not on the parser.

## 1. Local benchmark: Stockfish settings on this Mac (M4, 10 cores)

`scripts/analysis/stockfish_settings_bench.py`: 150 random positions after ply 20 from the
2024-01 sample, one thread, hash cleared per position, compared with a depth-20 reference.

| Setting | pos/s per core | best move = ref | median eval error (cp) |
|---|---:|---:|---:|
| depth 12, MultiPV 3 (our current default) | 4.7 | 63% | 36 |
| depth 12, MultiPV 1 | 19.5 | 65% | 35 |
| depth 10, MultiPV 1 | 40.1 | 60% | 44 |
| 100k nodes, MultiPV 3 | 3.1 | 73% | 20 |
| 50k nodes, MultiPV 3 | 6.2 | 69% | 25 |
| 20k nodes, MultiPV 3 | 15.0 | 65% | 39 |
| 20k nodes, MultiPV 1 | 13.7 | 70% | 26 |
| 5k nodes, MultiPV 1 | 41.5 | 61% | 42 |

Parallel single-threaded engines (20k nodes, MultiPV 3):

| Processes | pos/s total | ≈ games/hour (35 analysed plies) |
|---:|---:|---:|
| 1 | 12.3 | 1,300 |
| 4 | 31.1 | 3,200 |
| 8 | 38.3 | 3,900 |
| 10 | 37.8 | 3,900 |

Findings:
- **Node limits beat depth limits.** 50k nodes/MultiPV 3 is both faster (6.2 vs 4.7 pos/s) and
  closer to the reference (69% vs 63%, 25 vs 36 cp) than our depth-12/MultiPV-3 default.
  Node limits also make results reproducible across machines, which depth only partly does.
- **MultiPV is expensive**: MultiPV 3 costs ~4× at depth 12. Use it only where the
  top-k structure matters (Regan-style move-choice models), MultiPV 1 elsewhere.
- **The M4 scales to ~3× with 8 processes, not 10×**: it has 4 performance + 6 efficiency
  cores. Beyond 8 processes nothing is gained. Plan on ~4k games/hour locally.
- Caveats: 150 positions; best-move agreement with a depth-20 search is itself noisy; hash is
  cleared per position, so whole-game analysis (warm hash) runs somewhat faster.

## 2. Cost-saving strategies from the literature

- **Adaptive, multi-pass analysis** (ChessForensics paper, `docs/literature/papers/chessforensics-2026.pdf`, §"Engine analysis"):
  depth 4/MultiPV 3 on every position, depth 12/MultiPV 5 on all scoreable positions, and a
  depth-22/MultiPV-5 pass only on "critical" positions (played move ≠ engine top, eval swings,
  tactical complexity), capped at ~40% of plies. They also skip book moves, forced moves and
  |eval| > 6 pawns, which carry no signal. Deep pass covered 3.36M positions; a "lite" pass
  using Lichess's own evals extended ACPL stats to 226M positions.
- **Reuse existing evaluations**: Lichess `%eval` in the dumps (11% of games, biased toward
  rapid) and the cloud-eval API (covers openings only; see `lichess-data-and-labels.md`).
- **Skip parsing altogether for metadata**: the official HF Parquet `Lichess/standard-chess-games`
  queried with DuckDB filters games by rating/time control/date without touching PGN.

## 3. Tool landscape

**PGN parsing / storage**
- [rust-pgn-reader](https://github.com/niklasf/rust-pgn-reader) ([crate](https://crates.io/crates/pgn-reader)) by the python-chess author: README reports ~212k games/s single-threaded on a 24.8M-game Lichess month and ~2M games/s in parallel (author's numbers, high-end desktop CPU).
  Python binding: [rust_pgn_reader_python_binding](https://github.com/vladkvit/rust_pgn_reader_python_binding).
- python-chess is far slower: one write-up reports 25 min for 1M games vs ~15 s after a Rust rewrite ([chrnx.dev](https://chrnx.dev/blog/2026/03/30/processing-1m-chess-games-in-15-seconds-with-rust/); old comparison in [python-chess #80](https://github.com/niklasf/python-chess/issues/80)).
  For our scale (10³–10⁵ games) parsing takes seconds to minutes next to hours of engine time, so python-chess stays.
- DuckDB [chess extension](https://duckdb.org/community_extensions/extensions/chess) (`read_pgn`, reads `.zst` and globs) and [aixchess](https://duckdb.org/community_extensions/extensions/aixchess) (compact binary move encoding for querying huge collections; see the [Aix blog post](https://lichess.org/@/ProgramFOX/blog/aix-efficiently-storing-and-querying-chess-game-collections/7wVZlqIX)). No published throughput numbers.
- [pgn-extract](https://www.cs.kent.ac.uk/~djb/pgn-extract) for filtering; can read `zstdcat` from a pipe.
- [PAWN](https://huggingface.co/thomas-schweich/PAWN/commit/87cdae5ae4518f862ede8a3a206711a6dbfa5a5e) has a Rust + rayon Lichess → Parquet pipeline (tied to its own tokens).

**Fast move generation from Python** (all self-reported, unverified): [rust-chess](https://pypi.org/project/rust-chess/0.3.3/), [fastchess](https://pypi.org/project/fastchess/), [chessmg](https://pypi.org/project/chessmg/), [cython-chess](https://pypi.org/project/cython-chess/), [shakmaty-python-binding](https://pypi.org/project/shakmaty-python-binding/) (GPL, early). Only worth it if feature extraction, not the engine, becomes the bottleneck.

**Engine analysis at scale**
- Stockfish, one thread per process, node-limited (section 1). CPU-only: in the cloud, cheap many-core CPU machines, not GPUs, are the right buy for this step.
- [fishnet](https://github.com/lichess-org/fishnet/releases/tag/v2.8.1) (Lichess's distributed Stockfish client, Rust, ~64 MiB RAM per core, no GPU): only useful if we run our own work server across several machines.

**Neural shortcuts (GPU, batched)**
- Searchless transformers, ChessBench ([Ruoss et al., NeurIPS 2024](https://arxiv.org/pdf/2402.04494)): predict Stockfish values/action-values in one batched forward pass. Its dataset (530M states, 15B action-values ≈ 8,864 CPU-days of Stockfish) is public. Strong (~2,900 Lichess blitz) but below Stockfish; [oneply](https://github.com/bryjudy/oneply) reports a 52M model with ~180 evals/move matching Stockfish at ~4k nodes (self-reported).
  Possible use: a cheap first screening pass over many games, with Stockfish confirming flagged ones.
- Maia / Maia-2: no published batch-throughput numbers found; `maia2` runs batched in PyTorch, so we measure it ourselves on MPS when Phase 3 needs it.

## 4. Decisions for this project
1. Switch the default engine limit from depth 12 to **node limits** (≈50k nodes), MultiPV 1 by default, MultiPV ≥3 only for move-choice features.
2. Run **8 single-threaded Stockfish processes** locally (~4k games/hour).
3. Adopt a **two-tier schedule**: cheap pass on all positions, deep pass on critical ones (as ChessForensics).
4. Keep python-chess + HF Parquet/DuckDB; revisit the Rust PGN reader only for million-game runs.
5. For cloud: CPU spot machines for Stockfish, a small GPU only for Maia and model training.
