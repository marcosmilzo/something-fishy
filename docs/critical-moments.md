# Critical moments: a score for every position (started 2026-12-26)

Goal: tell when a player might want help. Nothing is hard-coded about who cheats when; the score is an input the data can use or ignore.

## Version 1 (agreed 2026-12-26)
**How much winning chance would a typical player of this rating lose here, on average?**

score = Σ over moves of (chance that he plays it, human model) × (winning chance it costs, Stockfish)

This is the *stakes* of `GLOSSARY.md`, now computed. It never looks at the move played or at the clock.
An obvious recapture scores near 0. A position where most players go wrong scores high.

## First look
`scripts/analysis/critical_score_look.py`: 22,313 positions from Niemann's classical games, Maia-3 and Stockfish 300,000 nodes. Half of the positions score below 1.6 points; the top 10% start at 8.3; the highest is 65.5.

| Since his previous turn, his winning chance | Average score | In the top 10% | Positions |
|---|---:|---:|---:|
| fell by 20 points or more | 3.8 | 10% | 116 |
| fell by 10 to 20 | 4.3 | 15% | 385 |
| changed by 2 or less | 2.6 | 6% | 13,223 |
| rose by 10 to 20 | 9.5 | 48% | 506 |
| rose by 20 or more | 15.3 | 62% | 135 |

**It finds the chance to punish a mistake. It mostly misses the moment after one's own mistake.** Among positions that are worse anyway (15 to 45% winning chance), a fall hardly changes the score.

Why: once worse, many moves are about equally bad for an engine, so little can be lost. For a person it is the moment to choose between a trick, a stubborn defence and a fortress.
A lead in the same direction from real cheating: in ChessFraud, help started after 28% of big falls (17 to 42) and 15% of stable moments (12 to 20) ([chessfraud.md](literature/chessfraud.md)).

## Two examples (chess-pro skill, `scripts/position_facts.py`, 2,000,000 nodes)
1. `2r5/1q3p1k/4p1p1/Q6p/1p6/1Pn1N1P1/P3PP1P/3R2K1 w - - 1 35`, slightly worse. Only Rd8 holds (44%). Maia-1 gives it 5%, and 47% to Rd2, which drops to 10%. Version 1 scores it 25: found.
   After Rd2, only Nxe2+ punishes; Maia-1 gives it 1%, and every other main move lets White back to about 50%.
2. `7r/pp2qpkr/2b3p1/3pPpPp/2pP1N1P/P1P2RP1/1P1Q4/5RK1 b - - 0 28`, clearly worse (17%) after a fall of 21 points. The three best moves cost the same. Version 1 scores it 0.1: missed, although a player would think hard here.

## Composite score (owner's idea, 2026-12-26)
Three kinds of critical moment, each with its own score, combined into one. The parts stay visible, so we can always say *why* a position counts as critical.

| Part | Question | How we measure it | Status |
|---|---|---|---|
| **One move decides** | Can he lose a lot by not finding it? | version 1 above | computed |
| **The ground has shifted** | Did his winning chance just change a lot, either way? | change since his previous turn | easy, no engine time |
| **Choosing how to suffer** | When worse, which move gives a *human* opponent the most ways to go wrong? | human model for the opponent's reply × what each reply costs | needs extra engine work |

Fortresses belong to the third part but come last: engines may call a position lost that cannot be won.

**Weights come from data, not from us.** Expected: the first part is the strongest. A simple model learns from ChessFraud's open players how much each part helps to predict where help starts, always tested on players it has not seen.
A part that adds nothing gets weight zero. Parts can also work together (a shift *and* one saving move), which a plain sum would miss, so that is tested too.

**Two different jobs, kept apart:**
1. *Where might he want help?* All three parts can speak here.
2. *Is this move evidence?* Mostly the first part: finding the one hard move says a lot. After a shift or in a lost position several moves are equally good, so the move itself says little.

## How far we really are (2026-12-27, after the owner's question)
**Not far.** Of what we planned, we tested one part (stakes) with one question (does help start there?).
- **Never tested:** the other two parts (the ground has shifted; choosing how to suffer) and their combination; critical-E against critical-ES; the score inside the detector; a cheater who gets help *only* at critical moments.
- **ChessFraud can say little about real choices:** the volunteers were ordered to cheat in 4 to 8 games and mostly helped themselves heavily.

Proposed next, in this order (waits for the owner):
1. **The selective cheater.** Honest games, help on only 1, 2 or 3 moves per game, at the most critical moments against random ones. How much winning chance does it buy, and after how many games do we notice?
2. **The contrast.** Does a player's evidence rise exactly where much is at stake, compared with his ordinary moves? A strong honest player is good everywhere; a selective cheater is good when it counts. The honest pilot players show how large this contrast normally is.
3. **A better definition of critical:** add how hidden the good move is, the shift after a shock, and the clock. Judge each by whether it makes 1 and 2 work better.
4. **Shock:** confirm the lead that help starts after a big fall, by the rotation rule.

## Test
Does help in ChessFraud (open players) start more often where the score is high, beyond what rating, move number and clock already say? Then the same for each part and for the composite. Limits: volunteers who were allowed to cheat, 32 players, blitz.

## Result (2026-12-26, `help_starts.py`, output `data/analysis/help_starts.txt`)
3,053 moments in 223 helped games of 30 open players, where the previous move was the player's own. Help starts in 17% of them. Compared inside the same game, after move number, clock and winning chance; four questions corrected together.

| Question | Change in the chance that help starts | p, corrected | Same direction in the four groups |
|---|---:|---:|---:|
| **Higher stakes (one standard step)** | **+3.7 points (+1.8 to +5.6)** | 0.001 | 4 of 4 |
| Winning chance fell by 10 more points | +2.0 (-0.4 to +5.0) | 0.32 | 4 of 4 |
| Winning chance rose by 10 more points | +2.1 (-0.6 to +6.1) | 0.34 | 2 of 4 |
| Stakes matter more for stronger players (300 points higher) | -0.1 (-1.6 to +1.4) | 0.94 | 2 of 4 |

- **Help starts more often where more is at stake: supported.** But the effect is small: 16% of the moments with the lowest stakes, 20% of those with the highest. Most help starts at ordinary moments.
- **Stronger players choosing more critical moments: no sign of it,** and the range leaves room only for a small effect.
- **After a big fall (more than 15 points) help starts 36% of the time** (25 to 49; 156 moments) against 15% when little changed. The straight-line test above does not confirm it: a lead.
- These players had orders to cheat, nothing to lose, and advice to use help "moderately". Real cheaters may choose differently.
- **Repeated with the correction layer (2026-12-27): same answer.** `help_starts.py --stakes ...`, only on moments that are not already decided (outputs `data/analysis/correction/help_starts_*.txt`). One standard step of stakes adds +3.7 points with Maia-3 as it is, +3.6 corrected, +3.4 with Allie, each time clearly above zero and in 4 of 4 groups. Still no sign that stronger players choose more critical moments.
