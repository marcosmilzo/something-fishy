# something-fishy 🐟

*Stockfish, but suspicious.* Research project on chess cheating detection: review existing chess cheating-detection approaches, build a labelled
dataset from the Lichess open database, and develop a new model or ensemble benchmarked
against the baselines.

## Objectives
1. **A new detection method,** tested against real cheating and compared with existing methods.
2. **A reconstruction of Chess.com's method** from published facts (smaller part).

## Deliverables
1. **Literature review**: `docs/literature/` (one note per source + `review.md` synthesis)
2. **Labelled dataset pipeline**: `src/fishy/ingest`, `src/fishy/label`, dataset card in `docs/data.md`
3. **Model + benchmark**: `src/fishy/features`, `src/fishy/models`, `src/fishy/eval`, results in `docs/results.md`

## Setup (macOS)
```bash
brew install uv stockfish lc0
uv sync --extra ml          # torch is in the optional "ml" extra
./scripts/download_maia.sh  # Maia-1 weights (1100–1900) -> models/maia/
./scripts/download_otter.sh # Otter weights (61 MB) -> models/otter/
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
- Stockfish on an M4: node limits beat depth limits; 8 single-threaded engines ≈ 4k games/hour (`docs/literature/fast-tools.md`).
- Engine plan: Stockfish + lc0 (second engine) + Maia-3 and Otter, cheap pass on all positions and a deep pass on critical ones (`docs/engine-pipeline.md`).
  Engine analysis is the main cost; it is CPU-bound, so cheap many-core CPU VMs fit it better than GPUs.
- Lichess's precomputed evals cover openings only (≈99% of plies 1–10, ≈0% after ply 30), so they can't replace Stockfish. See `docs/literature/lichess-data-and-labels.md`.

## Status
The detector we are building: `docs/detector-design.md`. Next steps and open questions: `docs/NEXT.md`. Vocabulary: `GLOSSARY.md`.

- [x] Phase 0: scaffold, engines, sample ingest, smoke tests
- [x] Phase 1: literature review (`docs/literature/review.md`)
- [ ] Phase 2: labels from Lichess account status (`tosViolation`) + dataset card
- [ ] Phase 3: features & baselines (Stockfish + lc0 + Maia-3 and Otter with our correction layer, two-pass schedule)
- [ ] Phase 4: sequence model / ensemble
- [ ] Phase 5: benchmark
