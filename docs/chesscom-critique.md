# A critical look at Chess.com's fair play (2026-12-25)

What is weak in what Chess.com has published, how its Strength Score probably works, and ideas we could build.
Facts about their system: [chesscom-fair-play.md](literature/chesscom-fair-play.md) and [niemann-report.md](literature/niemann-report.md).

**Limits of this critique.** We only see what they publish. "Not published" does not mean "not done". Our tests use one player's
classical games, because that is the only table of Strength Scores available, while their system is built for faster games.

## 1. How the Strength Score probably works

**Tested since, on 74 events:** [strength-score.md](strength-score.md). Partial credit for near-equal moves fits best.

**What they say** (report, pp. 9 and 7): similarity between the player's moves and the engine's strongest moves, over several games, from
0 to 150. Rating plays no part. Pure engine play gives 125–150; about 100 is the human maximum over several games. More time gives higher scores.
Openings and some endgames are removed and key moves get attention, though they do not say whether the score itself does this.

**What we measured** on the report's 75 over-the-board events, 623 games (`strength_score_fit.py`):

| Question | Result |
|---|---|
| How much does the engine's first-choice match rate (T1) explain? | 59% of the differences between events (tested on events left out) |
| T1 plus how often he was ahead or level? | 74% |
| Results (win rate) alone? | 18% |
| One more point of T1 | +1.3 points of score (95%: 1.1 to 1.5) |
| Straight line extended to T1 = 100% | about 140 (130 to 150), inside their 125–150 for an engine. Far outside the data, so only a consistency check |

**Our best guess (a hypothesis):**
1. Drop opening moves and some endgame moves.
2. Compare each remaining move with the engine's choices: full credit for the best move, probably partial credit for close ones.
3. Adjust for the type of position. For the same T1, events with more level positions score higher, as if mistakes made when the game is already decided were treated differently.
4. Average over the games and stretch to a 0–150 scale.
5. Separately, compare with the player's own past, with peers and with the time control.

**What we cannot tell:** whether step 2 uses match rate, evaluation loss or both; the engine and depth; the weights. A quarter of the differences stays unexplained.

**How to test it:** build our own version on online games with those steps, then check three published facts: engines land at 125–150, strong humans rarely pass 100, longer games score higher.

## 2. Criticisms

Ordered by how much they matter.

1. **No false positive rate.** Their page says they "minimize" it but gives no figure. Size makes this critical: January 2026 implies about 29 million active users.
   Wrongly closing just 0.01% of them a month would be about 2,900 honest people (arithmetic in `chesscom_critique_numbers.py`; we do not know the real rate).
2. **Appeals and confessions are used as proof.** Of about 28,000 appeals, 0.2% (about 56) were granted, by the same team that closes accounts. Only 28,000 of 314,000 closed players appealed.
   Confessions were tied to getting an account back (report, Exhibit C), so an innocent player also has a reason to confess.
3. **Table 2 is circular.** The report says it shows the system "can accurately identify players who have cheated". It lists only players who were caught and confessed: no honest players, no missed cheaters.
4. **The score alone separates poorly.** Those 24 grandmasters score from 70 to 103, and half are below 90, the level they say top players sustain in classical.
   Time controls are not given, so even this comparison is loose. The report itself says some cases were flagged despite a low score.
5. **One event is mostly noise.** Niemann's event scores vary by 5.4 points around his usual level. Chance in T1 alone would give about 4.0, a little over half of that variation. His best event (+15.0) looks striking,
   but the best of 75 purely random events would typically be +12.7 (95%: 8.9 to 18.2). The report ranks events without this correction.
6. **Two experts' numbers agree only moderately.** On 32 of the same events, Chess.com's overperformance and Ken Regan's public screening score correlate at 0.50 (95%: 0.17 to 0.74; `strength_vs_regan.py`).
   Their engine-match rates correlate at 0.71. So the choice of method matters.
7. **Weak evidence for some specific accusations.** Two Titled Tuesdays are listed as "likely cheated" in 10 of 10 games (16 June and 11 August 2020). In Regan's screening they are 1.5 and 0.7 standard deviations above expected,
   which is ordinary. This does not clear those games: screening is his rough first step, and Chess.com also used behaviour and review. But the report does not show what decided it.
8. **Every game or no games?** In 10 of 11 rows in Table 1, *all* listed games are "likely cheated", next to a chapter saying strong players cheat in only a few moves. No confidence is given for each game.
9. **Selective cheating is announced, not demonstrated.** An automatic ban for it started in May 2026, with no detection rate. Our estimate for a T1-type score over 9 games, at a 1% false positive rate:

   | Engine moves per game | Caught over 9 games | Over 50 games |
   |---:|---:|---:|
   | 1 | 4% | 16% |
   | 2 | 11% | 62% |
   | 3 | 26% | 95% |
   | 5 | 68% | 100% |

   This assumes help is used where he would find the move 30% of the time, and that noise shrinks neatly with more games, which favours the detector.
10. **The report contradicts itself.** It calls 90 the highest score sustained in classical (p. 9), but Table 3 gives Keymer 91.6, Firouzja 91.3, Niemann 90.9, Gukesh 90.8 and Praggnanandhaa 90.2. Dates also disagree between Exhibit B and Table 1.
11. **More closures are presented as success.** 435,910 closures could mean more cheaters, better detection, more bots or more mistakes. Nothing published separates these.
12. **Little recent outside review.** They cite a Harvard statistician (2016) and US Chess (2020). Both are to their credit, but they predate the current system, and we found no published results.
13. **Chat assistants are a gap nobody has addressed in public.** In December 2026 a streamer got moves from an AI that watches the screen (Skydive). His opponent saw it on his stream; we know of no algorithm that noticed.
    Such an assistant plays like a decent human, not like Stockfish, and floats over the board, so both engine matching and window tracking may miss it. Mechanism and evidence: [llm-assistance.md](literature/llm-assistance.md).

**What they do well:** several kinds of evidence instead of accuracy alone, unanimous human votes for titled players, second chances, Proctor, and no action on a score alone in titled cases.
Secrecy also has a real reason: details help cheaters. But a false positive rate gives nothing away.

## 3. Ideas we have not seen from them

They may do some of this privately. None appears in the material we read.

| # | Idea | Why it could be better | First test |
|---|---|---|---|
| 1 | **Would a human play this?** For each move, compare the chance that a player of this rating plays it (Maia, Otter) with the chance that someone with an engine does. Add up the evidence | An engine move everyone finds counts as almost nothing; one hard move counts a lot | Our main detector |
| 2 | **"Not enough information" as an answer.** Report how much cheating these games could have revealed | Stops "not flagged" being read as "clean", and weak cases being read as guilt | Expected evidence is already in our glossary |
| 3 | **Publish our error rate, with a trap test.** Insert 1, 2, 3 or 5 engine moves into honest games and publish recall at 1% and 0.1% FPR | The one number they do not give | Synthetic set, before any real accusation |
| 4 | **Find the assisted moves, not the assisted player.** Let help switch on and off inside a game | Fits selective cheating; shows *where* | Same synthetic set |
| 5 | **Attention that knows too much.** Does the player slow down exactly where the engine sees danger but humans of that rating normally do not? | Could catch the "one yes/no hint" case, even when the move played is not the engine's | Think time against critical positions, given how hard they look to human models |
| 6 | **Count evidence of innocence.** Human mistakes and missed chances in critical positions lower the score | Scores that only look for good play cannot clear anyone | Comes with idea 1 |
| 7 | **Correct for looking again and again.** Millions of players checked repeatedly will produce flukes. Use a statistical test that stays valid at every check | Keeps the promised false positive rate while monitoring | Simulate honest players checked after every game |
| 8 | **Which engine?** Test whether moves fit one engine at one short thinking time, not just "an engine" | The report itself says engines and depths disagree | Stockfish against lc0 on positions where they differ |
| 9 | **Attack our own detector.** Build cheaters who avoid suspicious moves, using Maia to pick human-looking ones | Shows what we miss before someone else does | After the first detector works |
| 10 | **A report the accused can read.** Key positions, chance of finding each move, evidence for and against | A person can answer it | Uses the chess-pro skill |
| 11 | **Does the level fit the account?** Estimate the strength of the moves, by any helper, and compare with the rating and the player's past | Catches help that is good but not engine-like, such as a chat assistant | Real 1800-2199 games scored as a 1000 account: `detectors_test.py` |
| 12 | **A third suspect: the language model.** Compare each move with what a human of that rating, an engine **and** a chat assistant would play | A fingerprint for a new kind of cheating | Ask two or three models for moves in stored positions (needs paid access) |

**Recommended first:** 1, 3 and 5. Idea 1 is the core, 3 tells us honestly whether it works, and 5 is the most original.
Risk for idea 5: strong players also sense danger, so it needs a careful comparison with honest players.
