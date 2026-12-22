# Where we left off (2026-12-21) and what to do next

## State
- Phases 0–1 done (scaffold, engines, literature review). Repo: `marcosmilzo/something-fishy` (private), project at `~/Projects/something-fishy` (moved out of iCloud).
- Downloaded to `data/external/` (gitignored): ChessForensics code + paper, MaksymSakundiak/chess-anti-cheat, 0x64RT tosViolation PGN (May 2026, 995 MB, checksum OK). Re-fetch with `uv run python scripts/download/external_sources.py`. The two big HF datasets are deliberately **not** downloaded.
- Stockfish benchmark done (`docs/literature/fast-tools.md`): node limits beat depth limits; 8 processes ≈ 4k games/hour on this M4.
- Engine plan written (`docs/engine-pipeline.md`): Stockfish + **lc0** (second engine) + Maia-2, cheap pass on every position, deep pass on **critical** positions (≤40% budget).
- `chess-pro` skill built and tested (2026-12-22): explains positions using `scripts/position_facts.py` (Stockfish + Maia-1). Results: `docs/chess-pro-test.md`. Still to add: lc0's own network and Maia-2.
- Fixed: the dump reader stopped after the first zstd frame (~4.7 MB), silently cutting off large samples. The 2,000-game sample is unaffected.

## Open discussion (start here)
Terms are defined in `GLOSSARY.md`. First decision: are **stakes** part of the definition of a critical position, or a separate feature?

**What exactly is a "critical" position?** We want to go deeper before coding. Questions to settle:
1. Two goals are mixed: (A) positions where a deeper search changes the measurement, (B) positions where the played move is most informative about engine help. Keep one list or two separate budgets?
2. Which human model defines "hard to find" (Maia-2 probability threshold, rating-conditioned)? Threshold 10%?
3. Turning points: eval window (±200 cp?) and best-vs-second gap (80 cp?) — fixed or rating-dependent?
4. Does criticality become a **feature/weight** in the detector (like Regan's complexity, Keren's critical moments), not just a compute schedule?
5. How to validate: calibration run (deep pass on all positions of ~300 games) + synthetic selective-cheating games (does the selection catch the injected engine moves?).
6. **Circular label (fix before Phase 2):** `docs/literature/lichess-data-and-labels.md` proposes "strong positive = marked account + elevated engine agreement". That builds the detector's own signal into the label. Find an independent way to grade positives.

## Draft: three meanings of "critical" (written 2026-12-21, to discuss)

1. **Measurement-critical**: the cheap pass may be wrong here (only-move, eval swing, mate,
   near-equal top moves). ChessForensics' rules. A compute question only: decides where deep
   search goes, not what counts as evidence.
2. **Stakes-critical**: the move decides the game. Use **win probability** instead of centipawns
   (Lichess: `WP = 1/(1+exp(-0.00368·cp))`): critical when best move and typical human move differ
   a lot in WP. Makes the "|eval| > 6 pawns" cutoff unnecessary (in won positions all moves have ~same WP).
3. **Evidence-critical**: a cheater and an honest player of the same rating would play differently.
   Compare honest = Maia-2 at the player's rating vs assisted = engine-preferred moves (Stockfish + lc0).
   Their divergence (KL), measured before seeing the move, is the position's **expected evidence**.
   Obvious recapture → none; quiet move Maia gives 3% at 1500 → a lot. Summed over a game this is a
   likelihood ratio, the same structure as Regan's and ChessForensics' statistics.

**Proposed definition:** critical = high expected evidence × stakes (selective cheaters use help
where the game is decided, Keren 2026). Measurement-criticality is used separately to order deep
search: high-evidence positions with unreliable cheap analysis go first.

**Pitfalls:**
- Honest baselines must be computed on the same kind of positions, per rating band.
- "Best move" depends on depth; wrong cheap pass → wrong evidence score.
- Timing: honest players think longer on hard positions; fast + accurate on high-evidence positions is a strong combined signal.
- Cheaters adapt: criticality is one signal among several.
- Rating handled by Maia conditioning; blitz may need its own thresholds.

**Proposed way to review it together (not started):** a script scoring every position of a few
games (some from the 0x64RT marked-player set, some honest) under all three definitions, to see
which moves each flags and where they disagree, then set thresholds from that.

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
