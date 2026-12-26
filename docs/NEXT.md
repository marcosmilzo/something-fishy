# Where we left off (2026-12-26) and what to do next

## Regrouping (2026-12-26): goals and decisions
Settled with the owner; the review continues, so the order of work below can still change.

**What this is for:** research good enough to publish or share, with every number checkable.

**Two objectives**
1. **Main: a new detection method.** Built on what we learned from Chess.com, Regan, Lichess and ChessForensics. Main idea to test: human models (Maia-3 and Otter) and critical moments catch cheaters that engine-only methods miss, at the same false positive rate.
2. **Smaller: rebuild Chess.com's method** as far as published facts allow. This is why we work on Niemann's events and the Strength Score.

**Decided**
- **We judge the player,** by combining games, and inside each game the moves. Move and game results stay visible as the explanation.
- **Real cheating comes first: ChessFraud.** 505 games at 5+0 between 49 volunteers, with every engine hint logged. All our detection rates so far come from cheating we inserted ourselves. The table is 2.16 MB (`chessfraud_size.py`); full paper read on 2026-12-26 (`docs/literature/chessfraud.md`): on real games none of their networks beats plain engine agreement.
- **The Strength Score stays:** it is the core of objective 2, and "credit above expected" is a candidate part of objective 1.
- **Parked, not dropped:** chat assistants, speedrun test, personal version per player, extra Maia-3 training.

- **ChessFraud split:** by player, 32 open (65%) and 17 locked (35%), fixed in `configs/chessfraud_split.json`. Never look at the locked players before the final test. Patterns are found and checked by rotating the open players in four fixed groups (`docs/patterns.md`).
- **Blitz first,** rapid second; classical only for Niemann.
- **A critical moment score for every position** (a composite of three parts with weights learned from data: `docs/critical-moments.md`). Nothing about who cheats when is hard-coded.
- **Look for several patterns:** help all the time, at critical moments, only when losing, and others the data shows. Each stays only if it adds something.
- **What we learn from ChessFraud:** only when and how help is used. Honest play is learned from Lichess.
- **Chess.com reconstruction:** at most three serious attempts to improve on 74%, then write up and stop. Attempts 1 and 2 done: their best-move rate is reproduced at 0.83, close to the limit, and Stockfish 15 from 2022 is worse (0.75; 65% instead of 74%). One attempt left: test the frozen formula on the 12 other named players with tournament scores in the same report ([strength-score.md](strength-score.md), attempt 3); search queued on 26 Dec behind the blitz games, then run `peer_strength_test.py` (`docs/strength-score.md`, "What the missing 26% looks like").

**Owner's hypothesis, to test:** strong players sense critical moments and cheat there; casual players use an engine in other situations too. First test: in ChessFraud, do higher-rated players ask for hints in more critical positions? The volunteers were allowed to cheat, so their habits may differ from real cheaters.

**The design of the detector and its missing pieces, in order: [detector-design.md](detector-design.md).** The list below is what is in progress now.

**Decided (2026-12-26, afternoon)**
- **Strength Score, attempt 3:** if the frozen formula gives reasonable results on the 11 players, write up and conclude. If it works only for Niemann, discuss together before anything else.
- **Thinking time:** tested, real but weak in one game ([thinking-time.md](thinking-time.md)). Test it again when games of one player are combined.
- **Strength jump (IPR), the owner's idea:** useful inside the detector as comparison with the player's own past, not for choosing who counts as a cheater. Tested on ChessFraud: no gain inside two evenings; needs dated games over months ([strength-jump.md](strength-jump.md)).
- **Critical moments:** help starts more often where the stakes are high (small effect); no sign that stronger players choose better moments ([critical-moments.md](critical-moments.md)).
- **Security check before use, always** (owner's rule, all projects): [security.md](security.md).
- **Help on or off** is our best score so far: [help-on-off.md](help-on-off.md). The dated-games plan waits for the owner: [between-games-plan.md](between-games-plan.md).
- **Allie 2.2** beats Maia-3 on fresh Lichess games of September 2026 (both run here) and of July 2026, most of all with little time left ([allie-test.md](allie-test.md)). On ChessFraud it foresees honest moves better but does not catch help better; its thinking-time forecast makes our time score better (69% against 63% AUC); added to credit above expected it is a lead, not proven ([thinking-time.md](thinking-time.md)).
- **Test games:** we use the authors' July set with the published answers, which costs no computing. 480 games of the September 2026 set (`strat-eval-v2`) are our own fresh test, run on 2026-12-26 (`lichess_test_run.sh`).
- **Maia-3 "ponder"** sees the clock and foresees thinking time; better than the normal 23M, behind Allie. All three human models run locked in.
- **Maia4All:** a light version of about 136 MB exists ([github-and-datasets.md](literature/github-and-datasets.md)); needs older games of the same players. Not downloaded.

**First results on real cheating (2026-12-26):** [detectors-test.md](detectors-test.md). Credit above expected is the score to beat; light help (up to 25% of the moves) is still close to guessing, so that is the target. Next: correction layer (trusted players and blitz set ready, engine search queued behind the masters on 2026-12-26, `deep_values_pass.py blitz --nodes 300000 --workers 8`, run again to continue: [correction-layer.md](correction-layer.md)), then move evidence with human models. Rules against lucky patterns, and the register of ideas: [patterns.md](patterns.md).

**Work in order**
1. ChessFraud: table, split and first description done. Deep search of the open players' positions started 2026-12-26 (`deep_values_pass.py chessfraud --nodes 300000 --workers 6`, run again to continue). Then the test in `docs/critical-moments.md` and our existing detectors on the open players.
2. Test the hypothesis above.
3. Correction layer for the human models (step 1 under "Suggested next steps"); then human models inside a detector for the first time.
4. Fairer artificial cheater with another engine (lc0); better combination of credit above expected and move evidence.
5. Engine time, resumable: the masters, about 3.1 hours (`deep_values_pass.py masters --nodes 300000`), queued on 2026-12-26 after ChessFraud and Stockfish 15 (`search_queue.sh`, run again to continue): deep search of the masters' games. Niemann's own games are done; the masters are the honest group they are compared with (objective 2).
6. To discuss: the circular label (open question 1), before Phase 2.

## Summary of 2026-12-25
- **Detectors:** Regan's method and move evidence rebuilt in Python and tested (`docs/detectors-test.md`).
- **Niemann:** games of 74 of the 75 events collected. Our index over all games is 50.0, where 50 is normal; not proof of honesty (`docs/niemann-games.md`, `docs/detectors-test.md`).
- **Strength Score:** our formula explains 74% of the differences between Chess.com's event scores. As a detector it needs to be compared with the position (`docs/strength-score.md`).
- **Human models:** Maia-3 tested on rapid and blitz, best in both; now the main model, with Otter second (`docs/otter-test.md`).
- **Correction to earlier results:** detection rates were optimistic, because the artificial cheater used our own search. With 25% help over ten games, Regan and move evidence catch 25% when the search differs, against 69% and 95% when it is the same.

## State
- Phases 0–1 done (scaffold, engines, literature review). Repo: `marcosmilzo/something-fishy` (private), project at `~/Projects/something-fishy` (moved out of iCloud).
- Downloaded to `data/external/` (gitignored): ChessForensics code + paper, MaksymSakundiak/chess-anti-cheat, 0x64RT tosViolation PGN (May 2026, 995 MB, checksum OK). Re-fetch with `uv run python scripts/download/external_sources.py`. The two big HF datasets are deliberately **not** downloaded.
- Stockfish benchmark done (`docs/literature/fast-tools.md`): node limits beat depth limits; 8 processes ≈ 4k games/hour on this M4.
- Engine plan written (`docs/engine-pipeline.md`): Stockfish + **lc0** (second engine) + Maia-3 and Otter, cheap pass on every position, deep pass on **critical** positions (≤40% budget).
- `chess-pro` skill built and tested (2026-12-22): explains positions using `scripts/position_facts.py` (Stockfish + Maia-1). Results: `docs/chess-pro-test.md`. Still to add: lc0's own network and Maia-2.
- Fixed: the dump reader stopped after the first zstd frame (~4.7 MB), silently cutting off large samples. The 2,000-game sample is unaffected.
- Regan's method and per-move evidence (ChessForensics' idea) rebuilt in Python and tested: `docs/detectors-test.md`.
- Cheating with a chat assistant (the Lacy case): `docs/literature/llm-assistance.md`.

## Decided (2026-12-22)
- Two definitions of a critical position, **critical-E** (evidence) and **critical-ES** (evidence × stakes), compared on data before we choose. See `GLOSSARY.md` and `docs/engine-pipeline.md`.
- Near-equal engine moves share the credit.
- Time counts: clock left can change whether a position is critical; think time changes the evidence of the move.
- "Unreliable" positions (ChessForensics' rules) are a separate, compute-only question.

## Decided (2026-12-25)
- **Maia-3 is the main human model, Otter the second opinion,** above all in time trouble. This replaces "no default". Maia-3 predicts best in rapid and blitz and is fairest to strong players; it cannot see the clock, Otter can (`docs/otter-test.md`).
- **Our own human model: a correction layer, not a new network.** Mandatory: the correction layer (step 1 below). Not mandatory: extra training for Maia-3, and a personal version per player.
- **Online fast games first.** Classical is left for a later stage.
- **Account age** decides whom to check first; it is never evidence of cheating.
- **No fixed number of games.** Three possible answers: "suspicious", "nothing unusual", "not enough information".
- **Compare players with their own past and with others at their rating.** The past alone fails for someone who always cheated or who starts studying seriously.
- **Speedrun test (later):** run the detector on new accounts that a known GM or IM used to climb from a low rating. Honest, very strong and rising fast: a hard test for false positives.
- **Rebuild the Strength Score** together, tested on the 75 published event scores. We have 616 games from 74 events (`docs/niemann-games.md`).

## Open questions
1. **Circular label (to discuss together, before Phase 2):** `docs/literature/lichess-data-and-labels.md` proposes "strong positive = marked account + elevated engine agreement". That builds the detector's own signal into the label. Find an independent way to grade positives. New input: marks come partly from Lichess's own timing and accuracy rules, and Irwin's filtered training has the same circularity (`docs/literature/lichess-irwin-kaladin.md`).
2. How much credit do near-equal moves share (how fast it falls with win probability)? Tune on the calibration run.
3. How do we correct the human models for strong players? They find only moves more often than Maia-1 (+17 points), Maia-2 (+12) and Otter (+9) expect at 2000+ in rapid (Maia-3: +5, blitz +3), so honest strong players would look suspicious (`docs/hard-moves-by-clock.md`). Answered there too: little time left makes people miss easier only moves (about 5 points under 60 s); for hard ones the effect is unclear.
4. Which ideas from `docs/chesscom-critique.md` to build first (suggested: 1, 3 and 5).

5. Test how language models choose moves in stored positions? Needs paid access: the owner decides (`docs/literature/llm-assistance.md`).

## Suggested next steps (in order)
0. **Strength Score as a detector: done** (`docs/strength-score.md`). As it is, it catches little online. Minus what honest players earn in the same kind of position ("credit above expected"), it is the best of our detectors against cheaters who vary their moves; move evidence is best against exact copying. Left over:
   - Artificial cheaters with another engine (lc0): our detectors look much better when the cheater uses our own search.
   - Deep search of the masters' games, to redo the Niemann comparison: `caffeinate -i uv run python scripts/analysis/deep_values_pass.py masters --nodes 300000` (about 3 hours).
1. **Correction layer for the human models (mandatory).** Combine Maia-3 and Otter and correct their chances for rating, clock left and how hard the move is, so that "20%" really means 20%. Open question 3 is the reason.
   - Learn it from players we have good reason to trust (such as verified titled players); test it on other players. Undetected cheaters in the training group would teach it that cheating is normal.
   - Remove computers first. Use games from after July 2025, which none of the models was trained on.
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
