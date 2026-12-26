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

## Test
Does help in ChessFraud (open players) start more often where the score is high, beyond what rating, move number and clock already say? Then the same for each part and for the composite. Limits: volunteers who were allowed to cheat, 32 players, blitz.
