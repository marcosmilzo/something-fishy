# Where we left off (2026-12-29) and what to do next

## Start here

**Where we are, on ChessFraud's 32 open players, one game at a time**
| Score | AUC, any help | AUC, light help (up to 25% of moves) |
|---|---:|---:|
| Credit above expected | 81% | 58% |
| Help on or off ([help-on-off.md](help-on-off.md)) | 86% | 66% |
| **Move evidence with Allie, in order** ([human-evidence.md](human-evidence.md)), 30 players below 2400, nothing learned from cheaters | **90%** | **73%** |

The 17 locked players confirm it once, with the finished detector. Everything below "Regrouping" is older background.

**Post about the work so far (drafts, 27 Dec):** [simple](post/simple.md) and [technical](post/technical.md). Update both when a headline number changes. Shared only after the final test on the 17 locked players ([DECISIONS.md](DECISIONS.md)). The owner likes how it is written. In the final version each result links to its section in our notes, so the notes must then be readable for outsiders.

**Playing style: tested twice** ([playing-style.md](playing-style.md)): strong players have a faint style, too faint to recognise a player (3 of 24 masters, 1 of 15 online; 5 needed) or to notice a change. Not in the detector; only a learned model of one player (Maia4All) could change that.

**Judged at the level he shows: done** ([critical-moments.md](critical-moments.md)). Honest strong players on a low account are left alone (Allie 1%, Maia-3 6%, limit 10%); careful cheaters noticed 59% with Allie, 25% with Maia-3 (needed 50 with both), so it does not replace the account's rating.

**Composite critical score: finished** ([critical-moments.md](critical-moments.md)). Part 3, choosing how to suffer: not confirmed; part 2 neither. The composite is stakes alone, already used in the selective-cheater test.

**One score per player: built and tested** ([player-score.md](player-score.md)). Move evidence over several games works: 0 of 28 honest players flagged, a quarter of the moves over 20 games noticed for 93% (Allie) and 90% (Maia-3); real help over three games 85% above the line. Thinking time is out. **Order inside the game stays: a critical decision that may change** (owner, [DECISIONS.md](DECISIONS.md)), to look at again for very high rated players and for one helped move per game.

**One or two helped moves per game, also from 2400 up: tested** ([player-score.md](player-score.md)). Order does not lose by the rule and stays. A second score on critical moves only sees one-move cheaters far better, but its line from 2400 up is not reliable: too few honest strong players.

**Done in the night of 27 to 28 December** (order agreed with the owner, [DECISIONS.md](DECISIONS.md)):
1. **Larger honest set from Lichess:** 279 players came in (40 at 800-1199, 50 in each group up to 2399, 89 from 2400 up), 67 MB, `data/raw/honest_set/`. Round 1 (5 games per player): all three programs done (300,000 nodes, above 650 centipawns in the quick search skipped; no smaller search passed). **Tested, interim, replaced by item 3** (`honest_set_test.py allie|maia3 --rounds 1`): the 1% line holds below 2400, not settled from 2400 up (2 of 73 flagged); order stays; second score not worth proposing yet ([player-score.md](player-score.md)).
2. **Chess.com check: done, no rating group passes** (`titled_tuesday_check.py`, [correction-layer.md](correction-layer.md)). From 3000 up both models clearly expect too little of honest players; below 2500 not shown rather than wrong. Our score judges nobody on Chess.com until the models have their own correction there (proposed, [DECISIONS.md](DECISIONS.md)). Of 3,388 players in the 69 events (131,429 games, 4 rounds missing at the source), 11 accounts are closed for fair play, 3 for abuse, 57 only "closed", 1 not found: all left out. The public profile pages (`titled_tuesday_closed_pages.py`) say the same for the first two; of the 57, 49 were closed by the players themselves and 8 pages say nothing. Which rule was broken is not public (engine help, but also shared accounts or arranged results). 6 of the 11 were last online on the day of their last Titled Tuesday (`titled_tuesday_closed_details.py`): a hint, no proof.
3. **Lichess set with 15 games per player: done, this result replaces item 1's** ([player-score.md](player-score.md)). Below 2400 the 1% line holds with Allie (4 of 205) but not with Maia-3 (7 of 205), so it is not settled. From 2400 up not settled either (1 and 2 of 74). Order stays. The second score passes with Allie (+22 points), not with Maia-3 (+7).

**28 December, both decided by the owner:**
1. **1% line from real honest players: done, it replaces the mixed line** ([player-score.md](player-score.md)). Shown below 2400, holds so far from 2400 up (73 players). It must be made for the number of games of the account judged.
2. **Correction for strong titled players in Titled Tuesday: done, right up to 3199** (`titled_tuesday_correction.py`, [correction-layer.md](correction-layer.md)). On 1,458 unused games both models pass in all four groups below 3200. From 3200 up not settled: Maia-3 passes, Allie misses once, in the safe direction.

**To finish (the owner said yes on 2026-12-28 to items 2 to 5, one after the other; item 6 is theirs):**
1. Titled Tuesday correction: done, up to 3199.
2. Full score test on titled players rated up to 3199: 240 players, 10 unused games each (`titled_tuesday_score.py`): **done, it works there by the fixed reading, with both models** ([player-score.md](player-score.md)). The Lichess line holds unchanged; help is noticed about as rarely as on Lichess.
3. Ordinary Chess.com players ([chesscom-ordinary-plan.md](chesscom-ordinary-plan.md)): players and games are here, **score test done** (`chesscom_ordinary_score.py`): on new games, with the correction, both models pass only from 400 to 1199, and there the Lichess line holds so far (78 players). From 1200 to 2399 they miss the pass mark by little, so the false alarms were measured there directly (`chesscom_middle_alarms.py`, added afterwards): every group holds so far, 7 (Allie) and 1 (Maia-3) of 259 above the line, but all together Allie is above 1%.
4. A cheater with another engine (`lc0_helper.py`): **done, robust by the fixed reading**: help from lc0 is noticed on average 4 (Allie) and 3 (Maia-3) points less than help from Stockfish; where we notice most, 13 and 10 points less ([player-score.md](player-score.md)). The installed lc0 runs only locked in ([security](security.md)).
5. Lichess accounts marked by the site: a noisy label, but the only look at likely real cheaters. **done** (`marked_accounts_score.py`): of 200 accounts 42% (Allie) and 46% (Maia-3) are above the 1% line, honest players about 1%. Not a detection rate ([player-score.md](player-score.md)).
6. Final rules, the owner's decisions. **Decided 2026-12-29** ([DECISIONS.md](DECISIONS.md)): two levels (flagged if both models are above the line, worth a look if one), one 1% line from honest Lichess players, second score shown but never flags, move order stays. Also: at least 10 games, where it says "cannot judge", what is shown with a result, shown level left out. **Still open:** rapid, after its test.
7. Freeze everything into one command: **built** (`scripts/judge_player.py`, frozen numbers in `configs/frozen/`, [player-score.md](player-score.md)). Open: one full run from a PGN file (`judge_trial.sh`, after rapid); it gives one score and the number of honest players who scored higher, no line (owner, 2026-12-29). For the final test the ChessFraud games still need to be fed to `judge()`.
8. Final test, once, on the 17 locked players.
9. Post, then the documentary.

The order and the ifs between the steps: `scripts/analysis/finish_chain.sh`. If ordinary groups do not fit even with a correction, our score judges nobody there and the write-up says so.

Rapid (decided 2026-12-28): the check is done, **both human models fit from 800 to 2399** with a small correction of their own ([correction-layer.md](correction-layer.md)); from 2400 up too few players. The score test on rapid (`rapid_score.py`, owner's yes on 2026-12-28) runs since 2026-12-29 (`rapid_chain.sh`): 169 players, 1,690 games, only 15 players below 1200; its reading is in its header.

Left out for now: World Championships, one player's personal style, the page with four tools. There are no known cheating games from Chess.com, so detection there rests on made-up help.

`allie_many.py` (several games in one reading) was never measured: the first try filled the memory. Not needed now.
The download hook records files made during a background download, also our own: check, then approve, each in its own command.

**After that:** a correction for Chess.com, then the full test of the player score there, only for groups that pass; World Rapid and Blitz Championships as a last check at the very top (proposed).

**Idea of the owner, to think through together, not started (2026-12-27): the story of this project as a "documentary",** a narrative of these days made from all our `.md` files. Material: the dated decisions and the ones that were replaced ([DECISIONS.md](DECISIONS.md)), the ideas tested and dropped ([detector-design.md](detector-design.md)), our mistakes and corrections in each results file, the Git history. To settle first: who it is for, its form (text, page or film script), and whether it waits for the final test like the post.

**Decisions: [DECISIONS.md](DECISIONS.md).** This file holds only the state and the next steps.

**Next steps, in order**
1. **Pilot games: done.** 28 players, 2,800 games, complete; nobody from 2400 up ([between-games-plan.md](between-games-plan.md)). Analysis is step 5.
2. **Niemann with the deep values: done.** Closer to Regan's published index (0.71, was 0.48); one event per method at the 1% line, about what luck gives ([detectors-test.md](detectors-test.md)).
3. **Blitz search: done and complete** (49,680 positions, `deep_values_complete.py blitz`). Allie does not do better on months it was trained on, so our honest games stay ([correction-layer.md](correction-layer.md)). Allie on the honest blitz games: `sh scripts/locked_run.sh data/analysis/allie .venv/bin/python scripts/analysis/allie_blitz.py`, done and complete (`data/analysis/allie/blitz.parquet`). **Correction layer for blitz: built and tested.** Allie needs none up to 2399; Maia-3's works, with one miss; from 2400 up both need it and are then right. The critical-moment test gives the same answer with it. Left: rapid (Allie has not run on the rapid games).
4. **Strength Score: done, third and last attempt.** The formula fitted on Niemann explains 73% (54 to 84) of the differences between the scores of 11 other players, unchanged ([strength-score.md](strength-score.md)). Marked accounts' games are packed as `.zst` (181 MB instead of 995).
5. **Pilot: done** ([between-games-plan.md](between-games-plan.md)). Honest players show no clear change from month to month. Help on half of the moves is seen after about 10 games, on a quarter after about 20 to 30, on a tenth not even after 50. Optimistic: the made-up cheater uses our own engine search.
6. **Move evidence with human models: done, our best score** ([human-evidence.md](human-evidence.md)). Over several games: **done**, a quarter of the moves is seen within 20 games, a tenth for a third to half of the players after 50 ([between-games-plan.md](between-games-plan.md)). Critical moments in depth ([critical-moments.md](critical-moments.md)): selective cheater and contrast **done**; contrast checked with real strong players: not enough alone; composite score **done** (stakes alone). Then **combine** it with time (help on or off), "fails enough?" and several games into one answer per player.
7. **Marked accounts:** label decided (open question 1); first find out which sorting facts are available.
8. A cheater with another engine (lc0): **done** ([player-score.md](player-score.md)).
9. **The page with four tools** as tabs: decided, mock-up with invented numbers in `docs/mockup/index.html`. Real data only once the pipeline exists; test bench first.

To go through with the owner on 27 Dec: the mock-up with its two sliders, the size of the full honest set. The contrast with real strong players shown 400 points too low: done, 13 to 15% flagged, limit was 10%, so not usable alone. Composite score, part 2 (shift): tested, not confirmed, adds nothing to stakes. Players from 2400 up: tested, the corrected models are right there; "cannot judge" is lifted.

## Regrouping (2026-12-26): goals

**What this is for:** research good enough to publish or share, with every number checkable.

**Two objectives**
1. **Main: a new detection method.** Built on what we learned from Chess.com, Regan, Lichess and ChessForensics. Main idea to test: human models (Allie, with Maia-3 always next to it as a check) and critical moments catch cheaters that engine-only methods miss, at the same false positive rate.
2. **Smaller: rebuild Chess.com's method** as far as published facts allow. This is why we work on Niemann's events and the Strength Score.

**Owner's hypothesis, to test:** strong players sense critical moments and cheat there; casual players use an engine in other situations too. First test: in ChessFraud, do higher-rated players ask for hints in more critical positions? The volunteers were allowed to cheat, so their habits may differ from real cheaters.

**The design of the detector and its missing pieces, in order: [detector-design.md](detector-design.md).**

## Summary of 2026-12-25
- **Detectors:** Regan's method and move evidence rebuilt in Python and tested (`docs/detectors-test.md`).
- **Niemann:** games of 74 of the 75 events collected. Our index over all games is 50.0, where 50 is normal; not proof of honesty (`docs/niemann-games.md`, `docs/detectors-test.md`).
- **Strength Score:** our formula explains 74% of the differences between Niemann's event scores and 73% between those of 11 other players. As a detector it needs to be compared with the position (`docs/strength-score.md`).
- **Human models:** Maia-3 tested on rapid and blitz, best in both; main model until 2026-12-26, when Allie replaced it (`docs/otter-test.md`, `docs/allie-test.md`).
- **Correction to earlier results:** detection rates were optimistic, because the artificial cheater used our own search. With 25% help over ten games, Regan and move evidence catch 25% when the search differs, against 69% and 95% when it is the same.

## State
- Phases 0–1 done (scaffold, engines, literature review). Repo: `marcosmilzo/something-fishy` (private), project at `~/Projects/something-fishy` (moved out of iCloud).
- Downloaded to `data/external/` (gitignored): ChessForensics code + paper, MaksymSakundiak/chess-anti-cheat, 0x64RT tosViolation PGN (May 2026, packed as `.zst`, 181 MB, content checksum OK). Re-fetch with `uv run python scripts/download/external_sources.py`. The two big HF datasets are deliberately **not** downloaded.
- Stockfish benchmark done (`docs/literature/fast-tools.md`): node limits beat depth limits; 8 processes ≈ 4k games/hour on this M4.
- Engine plan written (`docs/engine-pipeline.md`): Stockfish + **lc0** (second engine) + Maia-3 and Otter, cheap pass on every position, deep pass on **critical** positions (≤40% budget).
- `chess-pro` skill built and tested (2026-12-22): explains positions using `scripts/position_facts.py` (Stockfish + Maia-3 since 2026-12-26). Results: `docs/chess-pro-test.md`. Still to add: lc0's own network and Maia-2.
- Fixed: the dump reader stopped after the first zstd frame (~4.7 MB), silently cutting off large samples. The 2,000-game sample is unaffected.
- Regan's method and per-move evidence (ChessForensics' idea) rebuilt in Python and tested: `docs/detectors-test.md`.
- Cheating with a chat assistant (the Lacy case): `docs/literature/llm-assistance.md`.

## Open questions
1. **Circular label: decided 2026-12-27** ([DECISIONS.md](DECISIONS.md)): all marked accounts count, sorted by facts unrelated to move quality. Still to find out: which such facts we can get (date of the mark, quick losses). The "strong positive" of `docs/literature/lichess-data-and-labels.md`, which used engine agreement, is dropped.
2. How much credit do near-equal moves share (how fast it falls with win probability)? Tune on the calibration run.
3. How do we correct the human models for strong players? They find only moves more often than Maia-1 (+17 points), Maia-2 (+12) and Otter (+9) expect at 2000+ in rapid (Maia-3: +5, blitz +3), so honest strong players would look suspicious (`docs/hard-moves-by-clock.md`). Answered there too: little time left makes people miss easier only moves (about 5 points under 60 s); for hard ones the effect is unclear.
4. Which ideas from `docs/chesscom-critique.md` to build first (suggested: 1, 3 and 5).

5. Test how language models choose moves in stored positions? Needs paid access: the owner decides (`docs/literature/llm-assistance.md`).

## Older list of steps (2026-12-25, background)
0. **Strength Score as a detector: done** (`docs/strength-score.md`). As it is, it catches little online. Minus what honest players earn in the same kind of position ("credit above expected"), it is the best of our detectors against cheaters who vary their moves; move evidence is best against exact copying. Left over:
   - Artificial cheaters with another engine (lc0): our detectors look much better when the cheater uses our own search.
   - Deep search of the masters' games, to redo the Niemann comparison: `caffeinate -i uv run python scripts/analysis/deep_values_pass.py masters --nodes 300000`.
1. **Correction layer for the human models (mandatory).** Correct the chances of Allie (main model since 2026-12-26), and separately of Maia-3, for rating, clock left and how hard the move is, so that "20%" really means 20%. Open question 3 is the reason.
   - Learn it from players we have good reason to trust (such as verified titled players); test it on other players. Undetected cheaters in the training group would teach it that cheating is normal.
   - Remove computers first. Use games the model was not trained on: after July 2025 for Maia-3; for Allie July 2026 or after August 2026.
   - Done when, on unseen players, expected and real find rates agree within the 95% interval in every rating band, 2000+ included, for rapid and blitz.
2. Switch `src/fishy/features/engine.py` defaults to node limits (pass 1: few nodes, MultiPV 5, node count to be benchmarked; pass 2: 50k nodes, MultiPV 5) and a pool of 8 single-threaded engines.
3. Write `src/fishy/features/schedule.py` (pass-1 results → critical-E, critical-ES and unreliable plies, thresholds in YAML) with unit tests on hand-picked positions.
4. Add lc0 and Maia-3 wrappers; measure their speed on MPS (no published numbers).
5. Calibration run on ~300 games: tune thresholds and budget, first comparison of critical-E and critical-ES, and how often humans find hard moves by clock left and think time.
6. Then Phase 2: labelled dataset (Aug–Dec 2025 sample + account status via Lichess API).

## Possible follow-ups (not mandatory)
- **Extra training for Maia-3,** only if the correction layer is not enough: more strong players, more rapid games, and the clock, which it cannot see today. Probably needs a rented GPU. Its licence (AGPL-3.0) would cover the result.
- **Personal version:** how does *this* player usually play? Fits the decision to compare players with their own past, but needs many games per player.

## Reminders
- `data/raw/LumbrasGigabase_OTB_*.7z` (800 MB, 4 million over-the-board games, 2015-2024) are kept on purpose: source for a larger honest comparison group.
- Never build the dataset from games that already have `%eval`: Lichess analyses suspicious games more often (71% of games with very even move times against 21% of ordinary ones).
- `src/fishy/baselines/lichess_rules.py` and its test are AGPL-3.0 (translated from Lichess).
- Save all code as a script before running it, and add it to `docs/CODE-LOG.md`.
- ChessForensics has no licence file: reimplement ideas, don't copy code.
- Python stays the main language; Rust only if we ever parse whole Lichess months.
