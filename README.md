# something-fishy 🐟

*Stockfish, but suspicious.* Research project on chess cheating detection: review existing chess cheating-detection approaches, build a labelled
dataset from the Lichess open database, and develop a new model or ensemble benchmarked
against the baselines.

## Deliverables
1. **Literature review**: `docs/literature/` (one note per source + `review.md` synthesis)
2. **Labelled dataset pipeline**: `src/fishy/ingest`, `src/fishy/label`, dataset card in `docs/data.md`
3. **Model + benchmark**: `src/fishy/features`, `src/fishy/models`, `src/fishy/eval`, results in `docs/results.md`

## Setup (macOS)
```bash
brew install uv stockfish lc0
uv sync --extra ml          # torch is in the optional "ml" extra
./scripts/download_maia.sh  # Maia-1 weights (1100–1900) -> models/maia/
uv run pytest
```

## Data
Nothing in `data/` or `models/` is committed; scripts recreate it.
```bash
# stream the first 2000 rated blitz/rapid games with clocks from a monthly dump
uv run python scripts/sample_lichess.py --month 2024-01 --n 2000
```
Dumps are streamed and decompressed on the fly, so only the needed prefix is downloaded.

## Compute notes
- Stockfish at depth 12 / multipv 3 on an M4: ~4 moves/s per thread, ≈2k games/hour on 10 cores.
  Engine analysis is the main cost; it is CPU-bound, so cheap many-core CPU VMs fit it better than GPUs.
- Lichess's precomputed evals cover openings only (≈99% of plies 1–10, ≈0% after ply 30), so they can't replace Stockfish. See `docs/literature/lichess-data-and-labels.md`.

## Status
- [x] Phase 0: scaffold, engines, sample ingest, smoke tests
- [x] Phase 1: literature review (`docs/literature/review.md`)
- [ ] Phase 2: labels from Lichess account status (`tosViolation`) + dataset card
- [ ] Phase 3: features & baselines
- [ ] Phase 4: sequence model / ensemble
- [ ] Phase 5: benchmark
