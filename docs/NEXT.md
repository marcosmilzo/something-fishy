# Where we are (2026-12-30) and what to do next

This page holds only the state and the next steps. Decisions: [DECISIONS.md](DECISIONS.md). The longer history that stood here is in Git: `git show 5902836:docs/NEXT.md`.

## State in short
- **The detector is finished and frozen:** one command, one score per player, and how many of the 279 honest Lichess players scored higher over about as many judged moves ([player-score.md](player-score.md), [drawing](how-the-score-works.svg)).
- **The peer review is done and its fixes are in** ([peer-review.md](peer-review.md)). The count is fairer to players with short games, but not perfectly fair.
- **The final test is rehearsed** on the 32 open ChessFraud players. The 17 locked players have not been opened.

## Next steps, in order
1. **Final test, together with the owner, only on their "go",** in two parts ([how to record it](post/documentary.md#to-record-screen-recordings-only)). Mac plugged in, lid open. Record the screen at the start; it computes for about an hour and writes the result to a file **that nobody opens yet**. The reading is fixed in the header of `final_test.py`; it runs once.
   ```bash
   mkdir -p data/analysis/final_test && caffeinate -i nice -n 5 uv run python scripts/analysis/final_test.py locked --owner-said-yes > data/analysis/final_test/locked.txt
   ```
   Then make the replay page for the locked players. It prints nothing about the truth and was rehearsed on the open players:
   ```bash
   uv run python scripts/analysis/documentary_replay.py locked --owner-said-yes
   ```
   Open `data/analysis/final_test/locked/replay.html` in the browser, record replay and guesses, and only then open `locked.txt`.
   Passed if single games reach an AUC at most 10 points below the open players' 88%, and at most 1 honest set has 3 or fewer honest players above it.
2. **Write the result down,** whatever it is: [player-score.md](player-score.md), the README and both post drafts. Nothing in the detector changes because of it.
3. **Rapid into the command,** Lichess 800 to 2399, with the note that it catches less than blitz (decided).
4. **The post:** [simple](post/simple.md) and [technical](post/technical.md), each result linked to its note. Shared only after the final test, with the owner's yes, with the rules and credits of the [audit](audit-before-publishing.md).
5. **The documentary:** the owner chooses a [voice](post/documentary_script.md) and a [layout](post/documentary_layouts.html); then the voice recording over the [film page](post/documentary_film.html), chapter 10 and the ending after the test, the editing, and the owner's last yes.

**Left out for now:** World Rapid and Blitz Championships, one player's personal style, the page with four tools ([mock-up](mockup/index.html), invented numbers).

## What the detector can and cannot do
| | |
|---|---|
| Heavy help, as in ChessFraud | noticed: all 11 helped sets of the open players in the top 1% |
| Two helped moves per game at critical moments, no care, half of 25 games | 75% in the top 1% |
| One careful move per game | 2 to 4% in the top 1%, little more than luck gives |
| Help that stopped a while ago | mostly missed |
| A strong player on a new or low account | can score high without cheating |
| Not judged | fewer than 10 blitz games; Lichess below 800; Chess.com below 400, above 3199, or 2400 and up without a title (titled: 5-minute games only); anything but blitz |

## Open questions
1. A cheater whose rating has already risen should be harder to see. Not measured: the human models would have to run again with raised ratings.
2. The count still leans a little against players with short games ([peer-review.md](peer-review.md), problem 1). Not tuned further, to avoid fitting it to the same 279 players.
3. Do real cheaters use help the way the volunteers and our made-up helpers do? Unknown.
4. How do language models choose moves in stored positions? Needs paid access: the owner decides ([llm-assistance.md](literature/llm-assistance.md)).

## Possible later, not planned
- A model of one player's own style (Maia4All); extra training for Maia-3 (its licence, AGPL-3.0, would cover the result).
- "Does the plan continue?" with more real cases than ChessFraud's 53.
- Help in a middle stretch of games: the score assumes it lasts to the newest game.
- 100 games per honest player, for light help over long periods.

## Reminders
- `data/raw/LumbrasGigabase_OTB_*.7z` (800 MB, 4 million over-the-board games, 2015-2024) are kept on purpose: source for a larger honest comparison group.
- Never build a dataset from games that already have `%eval`: Lichess analyses suspicious games more often (71% of games with very even move times against 21% of ordinary ones).
- `src/fishy/baselines/lichess_rules.py` and its test are AGPL-3.0 (translated from Lichess).
- ChessForensics has no licence file: reimplement ideas, don't copy code.
- The download hook also records files made during a background download, our own included: check, then approve, each in its own command.
- `allie_many.py` (several games in one reading) was never measured: the first try filled the memory.
