# Where we left off (2026-12-21) and what to do next

## State
- Phases 0–1 done (scaffold, engines, literature review). Repo: `marcosmilzo/something-fishy` (private), project at `~/Projects/something-fishy` (moved out of iCloud).
- Downloaded to `data/external/` (gitignored): ChessForensics code + paper, MaksymSakundiak/chess-anti-cheat, 0x64RT tosViolation PGN (May 2026, 995 MB, checksum OK). Re-fetch with `uv run python scripts/download/external_sources.py`. The two big HF datasets are deliberately **not** downloaded.
- Stockfish benchmark done (`docs/literature/fast-tools.md`): node limits beat depth limits; 8 processes ≈ 4k games/hour on this M4.
- Engine plan written (`docs/engine-pipeline.md`): Stockfish + **lc0** (second engine) + Maia-2, cheap pass on every position, deep pass on **critical** positions (≤40% budget).

## Open discussion (start here)
**What exactly is a "critical" position?** We want to go deeper before coding. Questions to settle:
1. Two goals are mixed: (A) positions where a deeper search changes the measurement, (B) positions where the played move is most informative about engine help. Keep one list or two separate budgets?
2. Which human model defines "hard to find" (Maia-2 probability threshold, rating-conditioned)? Threshold 10%?
3. Turning points: eval window (±200 cp?) and best-vs-second gap (80 cp?) — fixed or rating-dependent?
4. Does criticality become a **feature/weight** in the detector (like Regan's complexity, Keren's critical moments), not just a compute schedule?
5. How to validate: calibration run (deep pass on all positions of ~300 games) + synthetic selective-cheating games (does the selection catch the injected engine moves?).

## Suggested next steps (in order)
1. Finish the "critical" discussion; record decisions in `docs/engine-pipeline.md`.
2. Switch `src/fishy/features/engine.py` defaults to node limits (pass 1: ~5k nodes, MultiPV 2; pass 2: 50k nodes, MultiPV 5) and a pool of 8 single-threaded engines.
3. Write `src/fishy/features/schedule.py` (pass-1 results → critical plies + reasons, thresholds in YAML) with unit tests on hand-picked positions.
4. Add lc0 and Maia-2 wrappers; measure their speed on MPS (no published numbers).
5. Calibration run on ~300 games to tune thresholds and the budget.
6. Then Phase 2: labelled dataset (Aug–Dec 2025 sample + account status via Lichess API).

## Reminders
- Save every analysis/API step as a script in `scripts/analysis/` before running it.
- ChessForensics has no licence file: reimplement ideas, don't copy code.
- Python stays the main language; Rust only if we ever parse whole Lichess months.
