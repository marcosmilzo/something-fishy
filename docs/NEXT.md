# Where we left off (2026-12-22) and what to do next

## State
- Phases 0–1 done (scaffold, engines, literature review). Repo: `marcosmilzo/something-fishy` (private), project at `~/Projects/something-fishy` (moved out of iCloud).
- Downloaded to `data/external/` (gitignored): ChessForensics code + paper, MaksymSakundiak/chess-anti-cheat, 0x64RT tosViolation PGN (May 2026, 995 MB, checksum OK). Re-fetch with `uv run python scripts/download/external_sources.py`. The two big HF datasets are deliberately **not** downloaded.
- Stockfish benchmark done (`docs/literature/fast-tools.md`): node limits beat depth limits; 8 processes ≈ 4k games/hour on this M4.
- Engine plan written (`docs/engine-pipeline.md`): Stockfish + **lc0** (second engine) + Maia-2, cheap pass on every position, deep pass on **critical** positions (≤40% budget).
- `chess-pro` skill built and tested (2026-12-22): explains positions using `scripts/position_facts.py` (Stockfish + Maia-1). Results: `docs/chess-pro-test.md`. Still to add: lc0's own network and Maia-2.
- Fixed: the dump reader stopped after the first zstd frame (~4.7 MB), silently cutting off large samples. The 2,000-game sample is unaffected.

## Decided (2026-12-22)
- Two definitions of a critical position, **critical-E** (evidence) and **critical-ES** (evidence × stakes), compared on data before we choose. See `GLOSSARY.md` and `docs/engine-pipeline.md`.
- Near-equal engine moves share the credit.
- Time counts: clock left can change whether a position is critical; think time changes the evidence of the move.
- "Unreliable" positions (ChessForensics' rules) are a separate, compute-only question.

- Human model for rapid: **Otter** beats Maia-1 and Maia-2 on unseen games, mainly thanks to the move history (`docs/otter-test.md`). To be confirmed with the owner as the default.

## Open questions
1. **Circular label (fix before Phase 2):** `docs/literature/lichess-data-and-labels.md` proposes "strong positive = marked account + elevated engine agreement". That builds the detector's own signal into the label. Find an independent way to grade positives.
2. How much credit do near-equal moves share (how fast it falls with win probability)? Tune on the calibration run.
3. Do we want classical games? The current filter keeps blitz and rapid only.
4. Does more time left help people find hard only moves? The first test had too few cases with little time left (`docs/otter-test.md`). Needs a sample aimed at those positions, comparing equally hard ones.
5. Which human model for blitz? Otter wins on rapid; it is untested on blitz.

## Suggested next steps (in order)
1. Switch `src/fishy/features/engine.py` defaults to node limits (pass 1: few nodes, MultiPV 5, node count to be benchmarked; pass 2: 50k nodes, MultiPV 5) and a pool of 8 single-threaded engines.
2. Write `src/fishy/features/schedule.py` (pass-1 results → critical-E, critical-ES and unreliable plies, thresholds in YAML) with unit tests on hand-picked positions.
3. Add lc0 and Maia-2 wrappers; measure their speed on MPS (no published numbers).
4. Calibration run on ~300 games: tune thresholds and budget, first comparison of critical-E and critical-ES, and how often humans find hard moves by clock left and think time.
5. Then Phase 2: labelled dataset (Aug–Dec 2025 sample + account status via Lichess API).

## Reminders
- Save every analysis/API step as a script in `scripts/analysis/` before running it.
- ChessForensics has no licence file: reimplement ideas, don't copy code.
- Python stays the main language; Rust only if we ever parse whole Lichess months.
