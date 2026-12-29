# Peer review before the final test (2026-12-29)

Asked for by the owner: read everything as if for the first time, before the locked players are opened. Written by Claude, who also built it, so it is **not an outside review**.
No locked player was used. No pass marks: every check here was made after the method was fixed.

**Verdict:** the method is sound enough to test. What it can notice is narrow.

**Fixed the same evening** (owner's yes): problems 1 (in part), 2, 3, 5, 6 and 7. Problem 4 stays open. The text below describes what the review found; *Now* says how it is since.

## Everything checked
| Part | Finding | Verdict |
|---|---|---|
| Learning from cheaters | the score learns nothing from them; marked accounts are only a noisy check | fine |
| Honest players leaking into model fitting | 0 of 279 helped fit a blitz correction; 0 of 240 titled players chose their correction's setting | fine |
| Human models on the comparison players | real / expected engine choice: 1.009 (Allie), 0.998 (Maia-3); by rating 0.97 to 1.03 | fine |
| Months Allie was trained on | real / expected by month 0.99 to 1.02; honest scores steady across months | fine |
| Engine repeatability | 220 of 220 positions: same first choice, same value | fine |
| Settings chosen by hand | AUC (marked against honest) stays 76.8 to 79.0% across other settings; ours 78.1% | not overfitted |
| Rating fairness | 5 to 17% of each rating group in the honest top 10% | fine |
| Titled Chess.com players | 5 to 10% in the honest Lichess top 10%; 12 to 13% with the new count | fine |
| Ordinary Chess.com players 800 to 1199 | 22% (9 of 40) in the top 10% | **problem 5** |
| The count | favours short games against the player | **problem 1** |
| Comparison group | only long-standing, very active accounts | **problem 2** |
| What it notices | narrow | **problem 3** |
| The command | crashes and gaps on some inputs | **problem 6** |
| Front page | describes the replaced 1% lines | **problem 7** |

Numbers: `scripts/analysis/review_checks.py`, `review_audit.py`, `review_detection.py`, `review_command_check.py`; outputs in `data/analysis/review/`.

## Problems
**1. The count compares the same number of games, not of moves.** Fewer judged moves give an honest player a higher score (rank link -0.48). With 10 games, the quarter with the fewest moves is in the top 10% 17% of the time, the quarter with the most 4%. Honest players over about 127 moves reach the top 10% from -1.06, over about 302 moves from -1.43.
*Now:* the count takes honest players over about the same number of judged moves; the score is unchanged. **It helps, but does not remove the problem** (`count_by_moves_check.py`): the link between a player's place and the number of moves falls from 0.48 to 0.15 with 10 games and from 0.45 to 0.24 with 25. With 10 games the quarter with the fewest moves is still in the top 10% 16% of the time, the quarter with the most 6%; with 25 games 10% and 6%. Not tuned further: that would fit the count to the same 279 players.

**2. The comparison group is settled players.** A new account or a fast improver can score high without cheating (400 points stronger than the rating: about half flagged after 50 games, [human-evidence.md](human-evidence.md)). Some honest players also score high repeatedly (odd against even games: rank link +0.29).
*Now:* every answer says so.

**3. What the finished score notices** (never measured in this form before). Made-up help from our own engine in half of the games; share of helped accounts, average of ten kinds of help. By chance alone an honest account would be in these groups about 1% and 10% of the time.

| | At most 3 of 279 honest higher | At most 28 higher |
|---|---:|---:|
| 10 games, help in the newest half | 11% | 39% |
| 25 games, help in the newest half | 21% | 51% |
| 10 games, help in the **older** half (stopped) | 7% | 27% |
| 25 games, help in the **older** half (stopped) | 9% | 29% |

(Measured again with the new count; before it 11, 20, 7 and 8% in the first column.)
- A careful cheater with one move per game is noticed 2 to 4% of the time: practically not at all.
- The best case, two moves per game at critical moments with no care, 25 games: 75%.
- The score assumes help lasts to the newest game, so help that stopped is mostly missed.
*Now:* on the front page. No change to the score.

**4. The rating is taken as honest.** A player who has cheated for long has a higher rating, so the models expect stronger moves and the evidence shrinks. Our made-up help does not raise the rating, so the numbers above are **too kind for long-time cheaters**. Not measured; measuring it means rerunning the models.

**5. Ordinary Chess.com players rated 800 to 1199** look unusual about twice as often as they should. The command warned only from 1200. The new count does not change this (9 of 40).
*Now:* it warns from 800.

**6. The command** (`scripts/judge_player.py`):
- crashes on an unknown rating (`?`) in the file;
- a misspelled name answers "only 0 usable blitz games";
- ignores the `BOT` title that Lichess files carry (read from the code);
- for ordinary Chess.com players at a group boundary (such as 1200), the model and the correction can use different groups (read from the code).
*Now:* all four fixed, the first three with tests; the six trial cases give an answer (`data/analysis/review/command.txt`). A file with only unknown ratings answers "only 0 usable blitz games".

**7. The front page** (`README.md`, post drafts) gave results for scores with a 1% line, which the finished detector no longer has.
*Now:* the front page shows the finished score; the post drafts have a section on it.

## Parts that could be simpler (no change proposed)
One human model does as well as two (AUC 77.6 and 78.1); averaging games does as well as "help started at some game" (77.9); reading moves in order helps a little (77.0 without). Marked accounts are too noisy and too whole-account to judge partial help, which these parts were built for. Cutting them now on this evidence would be its own overfitting.

## What the final test can and cannot show
- **Check 1** judges one game at a time; the tool never does (it needs 10). With 17 players the range is wide, so a real drop of about 10 points could pass or fail by luck.
- **Check 2** (honest games) rests on fewer than about 10 sets: it can show a clear failure, not a low false alarm rate.
- ChessFraud's volunteers **had to cheat** and were told to hide it; the helper was an engine of the same family as ours. Ratings are mostly their Lichess ratings (4 of 49 converted from Chess.com by adding 300).
- A pass means **"it did not fall apart on people it never saw"**, not "it is proven". The reading stays as fixed.

## Rehearsal on the 32 open players (run 2026-12-29)
`scripts/analysis/final_test.py open`, output `data/analysis/final_test/open.txt`. These players were used in many earlier tests, so this is the kind end. Run again with the new count: the same numbers.

| | Result |
|---|---:|
| One game at a time: AUC (204 helped, 312 honest games) | 88% (83 to 92), so the locked players need 78% |
| Honest sets with at most 3 of 279 higher | 0 of 17 |
| Honest sets with at most 28 higher | 2 of 17 |
| Helped sets with at most 3 higher | 11 of 11 |

The volunteers used far more help (about 23 assisted moves per assisted game, [chessfraud.md](literature/chessfraud.md)) than the careful cheater of problem 3 (one or two), which is why both results can be true.

## Not checked
- Whether real cheaters behave like the made-up help or the volunteers.
- Problem 4, the rating of long-time cheaters.
- The second score (3 most critical moves) in its finished form; from 2400 up its false alarms were already too high ([player-score.md](player-score.md)). It never flags anyone.
- Another helping engine against the finished score (tested earlier against the 1% line version).
- An outside reader.
