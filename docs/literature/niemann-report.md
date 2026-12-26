# Chess.com's Hans Niemann report (October 2022)

- Report, 72 pages: `papers/chesscom-niemann-report-2022.pdf`, the file embedded in [Chess.com's own post](https://www.chess.com/blog/CHESScom/hans-niemann-report).
- FIDE Ethics Commission decision, 15 pages (Dec 2023): `papers/fide-edc-carlsen-niemann-2023.pdf`, from [FIDE](https://www.fide.com/decision-on-the-magnus-carlsen-hans-niemann-case/).
- Fetch both with `scripts/download/niemann_report.sh`. Read 2026-12-25.

About 20 pages are text; the rest is charts, a table of events, and emails. There are no games, moves or per-move numbers, but Strength Scores of other players are in tables and charts: see below.

## What was claimed, admitted and found
| Question | Chess.com (2022) | Others |
|---|---|---|
| Online | "Likely cheated" in more than 100 games, 2015 to Aug 2020, some with prize money, 25 while streaming | Niemann publicly admitted cheating online at 12 and 16, but not in prize events or on stream. Ken Regan, for FIDE, analysed **some** of these games and found cheating in **32–55** |
| Online after Aug 2020 | No evidence | Regan agrees |
| Over the board | "Lack of concrete statistical evidence"; his Strength Score ranked 6th of 13 peers | FIDE's panel found no statistical evidence in the Sinquefield Cup and 13 other tournaments |

Afterwards: the lawsuit was settled in Aug 2023 and Niemann reinstated; Chess.com [said](https://www.chess.com/blog/CHESScom/chess-com-concludes-legal-dispute-with-hans-niemann-niemann-to-return-to-chess-com) it stands by the report,
including that it found no determinative evidence of cheating in person. In Dec 2023 FIDE fined Carlsen €10,000 for withdrawing without a valid reason and cleared him of the other charges.

## What it reveals about their method (pp. 7–11)
Compare moves with the engine; remove openings and some endgames; **focus on key or critical moves**; compare with the player's own past and with peers;
test how improbable the result is; check browser behaviour; **compare time used with the difficulty of the move**; expert review.
- **Leaving the window ("toggling"):** the letter to Niemann (p. 58) says he played "much better while toggling to a different screen". Same signal as Lichess's blurs.
- **Score alone does not decide.** 24 grandmasters who confessed had Strength Scores from 69.91 to 103.27 (Table 2). Niemann's 2020 score was 85.50.
- **Classical is out of scope:** their system covers 1 to 60 minutes per game. For longer games "the line can get very hard to draw".

## Whose Strength Scores does it show? (read 2026-12-26)
Names on the charts read with `scripts/analysis/strength_score_charts.py`. **Owner's rule: we use tournament (over-the-board) scores only.**

| Where | Players | What | Played where | Use |
|---|---|---|---|---|
| Appendix X.3, p. 52 | Niemann | exact score of 75 events | tournaments | yes, used |
| Table 3, pp. 11-12 | Niemann and 11 others | exact scores, start (2014) and end (2022) | classical tournaments, stated | yes; how start and end were computed is not explained |
| Figure H, p. 16 | Niemann and 12 others | overall score since 2022 against 2500+, 87 to 93, as bars | "all OTB games", stated; speed not stated | yes, read from the picture |
| Appendix X.2, pp. 37-49 | the same 13 | one dot per event, by age; dot size = number of moves | event scores in the over-the-board section | yes, read from the picture |
| Appendix X.1, pp. 23-35 | the same 13 | distribution of scores per game | over-the-board section; the chart itself does not say it | shape only |
| Appendix X.2, p. 50 | Igors Rausis | one dot per event, by month | not stated on the chart, and the text never mentions him | **check first** |
| Figure A, p. 12 | also Bobby Fischer | improvement only, no score | over the board, stated | no |
| Table 2, pp. 9-10 | 24 unnamed grandmasters | exact scores | scores when their Chess.com accounts were closed: online | **no** |

The 13: Niemann, Abdusattorov, Carlsen, Deac, Erigaisi, Esipenko, Firouzja, Gukesh, Keymer, Nihal Sarin, Praggnanandhaa, van Foreest, Xiong. Carlsen is not in Table 3.
**Chance for attempt 3:** freeze our formula, fitted on Niemann only, and test it on these players. Done for 11 of them, see attempt 3 in [strength-score.md](../strength-score.md); Carlsen's chart covers 2002-2009, before our archives start.
The dots can be read to about 0.01 points (`strength_score_dots.py`, checked on 43 of Niemann's events); a dot sits on the last day of the tournament, 2 days before to 3 after.

## Weak points
1. **No false positive rate.** Table 2 lists only people who confessed. It says nothing about honest players with the same scores.
2. **Confessions were encouraged.** In Exhibit C, the player is refused the details without "at least some admission", and offered a new account in return.
3. **Two experts, different counts.** 100+ against 32–55, though on different sets of games. How many games were cheated in is uncertain even with a confession.
4. **Inconsistent dates.** The letter (Exhibit B) and Table 1 disagree on several matches, e.g. Naroditsky on July 28 against April 11, Paravyan on July 25 against June 19.
5. **Small samples over-read.** Table 5 compares 3 rounds with 6; the report itself says to draw no conclusion.

## What we take from it
- **Critical moves:** they also focus there, which supports our critical-E / critical-ES work.
- **The one-move limit:** Regan estimates a cheater needs about **three moves per game over 6 to 9 rounds** to have a fair chance of being caught by his method (FIDE decision, 12.7).
  Our synthetic test should cover 1, 2, 3 and more assisted moves per game.
- **Labels:** confession, account mark and statistical score are three different things. Keep them separate.
- **No single game:** report evidence over a set of games, with its uncertainty.
