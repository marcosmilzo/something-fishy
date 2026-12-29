# Peer review before the final test (2026-12-29)

Asked for by the owner: read the method as if for the first time, before the locked players are opened. Written by Claude, who also built it, so it is not an outside review.
Numbers: `scripts/analysis/review_checks.py`, output `data/analysis/review/checks.txt`. No locked player was used. No pass marks: these checks were made after the method was fixed.

## Holds up
- **Not tuned into a corner.** Telling 200 marked accounts from 279 honest players (AUC, ten games) stays between 76.8% and 79.0% across other settings and simpler versions; ours is 78.1%.
- **Ratings are treated about alike:** 5 to 15% of each rating group is in the honest top 10% (ten games; 8 to 17% with 25).
- **Honest players were chosen without looking at how well they played** (account age, number of games, no mark), and none below 2400 helped fit a correction.
- **Titled Tuesday players** fall in the honest Lichess top 10% about as often as they should (5 to 10%).

## Problems
1. **The count compares the same number of games, not the same number of moves.** The more moves, the lower an honest player's score (rank link -0.48 with 10 games, -0.45 with 25). So a player with short games probably looks more unusual than they are. Proposed: count against honest players over about the same number of judged moves. The score itself does not change.
2. **The comparison group is very settled:** long-standing, very active accounts. A new account or a fast improver can score high without cheating (400 points stronger than the rating: about half flagged after 50 games, [human-evidence.md](human-evidence.md)). Nothing in the command warns about this. Proposed: say it in every answer.
3. **Some honest players score high again and again** (same player, odd against even games: rank link +0.29; 6 in the top 10% both times, chance 3). A second batch of games is not an independent second opinion.
4. **Some parts add little here.** One human model does as well as two (77.6 and 78.1); averaging games does as well as "help started at some game" (77.9). Reading moves in order helps a little (77.0 without). This comparison uses noisy labels and whole accounts, so it cannot judge partial help, which those parts were built for. Proposed: keep the score, report this.
5. **Ordinary Chess.com players rated 800 to 1199** land in the honest top 10% more often: 9 of 40 (22%). The warning now starts at 1200.

## What the final test can and cannot show
- ChessFraud's games were played on the authors' own site; **we do not know what its ratings mean**, and the human models depend on the rating.
- The players are volunteers who **had to cheat** in some games and were told to hide it ([chessfraud.md](literature/chessfraud.md)).
- Check 1 (one game at a time) tests the ingredient, not the tool, which refuses fewer than 10 games. With 17 players the range is wide, so a real drop of about 10 points could pass or fail by luck.
- Check 2 (honest games) rests on fewer than about 10 sets: it can show a clear failure, not a low false alarm rate.
- So a pass means **"it did not fall apart on people it never saw"**, not "it is proven".
