# Where we are (2027-01-01) and what to do next

This page holds only the state and the next steps. Decisions: [DECISIONS.md](DECISIONS.md). The longer history that stood here is in Git: `git show 50727fc:docs/NEXT.md`.

## State in short
- **The detector is finished and frozen:** one command, one score per player, and how many of the 279 honest Lichess players scored higher over about as many judged moves ([player-score.md](player-score.md), [drawing](how-the-score-works.svg)).
- **The peer review is done and its fixes are in** ([peer-review.md](peer-review.md)). The count is fairer to players with short games, but not perfectly fair.
- **The final test is passed,** at the limit for honest play: AUC 87% on the 17 locked players (88% on the open ones), 1 of 8 honest sets at the very top ([player-score.md](player-score.md)). Nothing in the detector changes because of it.

## Next steps, in order
1. **Rapid into the command,** Lichess 800 to 2399, with the note that it catches less than blitz (decided).
2. **The post:** [simple](post/simple.md) and [technical](post/technical.md), each result linked to its note. Both have the final result. Shared only with the owner's yes, with the rules and credits of the [audit](audit-before-publishing.md).
3. **The documentary is finished** (1 January 2027), in two versions, both only on this computer in [documentary](../documentary/)`/video`. The short one is on YouTube, uploaded by the owner: https://youtu.be/ZJolZ9mqGhU. The long one is not published.

   | | Short (for YouTube) | Long |
   |---|---|---|
   | File | `something-fishy.mp4`, 14:43 | `something-fishy_long.mp4`, 17:20 |
   | Description | [short](post/documentary_description_short.txt) | [long](post/documentary_description.txt) |

   Title: "Something fishy: can a holiday project catch a chess cheater?" Thumbnail: `documentary/thumbnail/2_would_you.png`.

   **Before it goes public:**
   - the creators' permission for the clips (0:08 to 0:53);
   - a last full viewing by the owner;
   - the GitHub project public first, so that the link works: from a new, empty GitHub project with the same name, done together with the owner;
   - no advertising on the video (Lumbra's games are non-commercial);
   - a copy of `documentary` and `data/film` on an external disk.

   **To change a part:** edit, `documentary_voice_even.py`, `documentary_cues.py`, `documentary_film.py`, then `documentary_whole.sh` with the chapter numbers; check with `documentary_whole_check.py` and `documentary_loudness.py`. The parts of the long film are in `data/film/long_version/`. Which recording is used for each chapter: `git show 90154f5:docs/NEXT.md`.

## What the detector can and cannot do
| | |
|---|---|
| Heavy help, as in ChessFraud | noticed: all 11 helped sets of the open players in the top 1% |
| Two helped moves per game at critical moments, no care, half of 25 games | 75% in the top 1% |
| One careful move per game | 2 to 4% in the top 1%, little more than luck gives |
| Help that stopped a while ago | mostly missed |
| A strong player on a new or low account | can score high without cheating |
| Not judged | fewer than 10 blitz games; Lichess below 800; Chess.com below 400, above 3199, or 2400 and up without a title (titled: 5-minute games only); anything but blitz |

## Ideas for further work
Eleven ideas, each with what we know, the first step and what it needs: [ideas.md](ideas.md). The same ones are open items on GitHub, made with `scripts/analysis/ideas_to_github.py`; run it again after moving to a new GitHub project. None is decided except rapid.

## Reminders
- `data/raw/LumbrasGigabase_OTB_*.7z` (800 MB, 4 million over-the-board games, 2015-2024) are kept on purpose: source for a larger honest comparison group.
- Never build a dataset from games that already have `%eval`: Lichess analyses suspicious games more often (71% of games with very even move times against 21% of ordinary ones).
- `src/fishy/baselines/lichess_rules.py` and its test are AGPL-3.0 (translated from Lichess).
- ChessForensics has no licence file: reimplement ideas, don't copy code.
- The download hook also records files made during a background download, our own included: check, then approve, each in its own command.
- `allie_many.py` (several games in one reading) was never measured: the first try filled the memory.
