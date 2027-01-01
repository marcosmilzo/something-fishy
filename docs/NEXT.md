# Where we are (2026-12-30) and what to do next

This page holds only the state and the next steps. Decisions: [DECISIONS.md](DECISIONS.md). The longer history that stood here is in Git: `git show 5902836:docs/NEXT.md`.

## State in short
- **The detector is finished and frozen:** one command, one score per player, and how many of the 279 honest Lichess players scored higher over about as many judged moves ([player-score.md](player-score.md), [drawing](how-the-score-works.svg)).
- **The peer review is done and its fixes are in** ([peer-review.md](peer-review.md)). The count is fairer to players with short games, but not perfectly fair.
- **The final test is passed,** at the limit for honest play: AUC 87% on the 17 locked players (88% on the open ones), 1 of 8 honest sets at the very top ([player-score.md](player-score.md)). Nothing in the detector changes because of it.

## Next steps, in order
1. **Rapid into the command,** Lichess 800 to 2399, with the note that it catches less than blitz (decided).
2. **The post:** [simple](post/simple.md) and [technical](post/technical.md), each result linked to its note. Both have the final result. Shared only with the owner's yes, with the rules and credits of the [audit](audit-before-publishing.md).
3. **The documentary:** everything the owner needs is in the folder [documentary](../documentary/): the script, the slides, the intro, and `voice` and `video` for the recordings (local only; the first three are links to `docs/post`). the [slides](post/documentary_film.html) and the [script](post/documentary_script.md) are complete, with the result. The [intro](post/documentary_intro.md) plays in the browser with the real clips and is approved. The owner's opening (take 4 of New Recording 21 and DO01030013, camera seconds 32.6 to 44.5) is approved and runs into it, up to the title "something-fishy" with the GitHub link: `4 Opening and intro`. The clips are recorded and trimmed (`documentary/video/clips_ready.mp4`, 45.3 s, for the preview). The owner filmed three pieces again on 2027-01-01 (sound: `New Recording 21 copy` = opening, `20 copy` = end of chapter 11, `22 copy` = before the credits). Next: show the owner these three on their own; the whole film is built only after their yes. Left: the owner goes through them, the voice recording, the editing, and the owner's last yes.
   - **The whole video so far in one go** (opening, clips, all chapters, credits; about 18 minutes): `documentary_intro.html?opening&all`. A chapter joins by itself once it has its cues.
   - **Voice, chapter by chapter:** 0a, 0b, 1, 2 and 3 are in, each moving its own slides (`documentary_film.html?voice#1`, `#2`, `#3`, `#8`; which recording is used: [DECISIONS](DECISIONS.md)). **The owner records all of it again in one session** (the recordings sound too different from each other); **nothing goes into the film until all are recorded.** **Since 1 January 2027 from scratch, one recording at a time, starting at 0a: chosen so far: 0a = New Recording 43 of 09:16 (`data/film/voice_0a/0a_43_01Jan-0916.m4a`, compare the next ones with it); 0b = New Recording 45 of 09:19 (`data/film/voice_0a/0b_45_01Jan-0919.m4a`; slide to change to "at this rating" and "more than 40 hours of computing"); 1 = New Recording 56 of 09:34 (`data/film/voice_0a/1_56_01Jan-0934.m4a`, pitch as recorded; slide text to change to "a person like me"). 2 (all of it) = New Recording 67 of 09:46 with its ending, from "How likely is this move", from New Recording 79 of 09:55 (`data/film/voice_0a/2_67_with_79.m4a`, the new part starts at 88.1 s; pitch never changed by computer). 3 = New Recording 82 of 10:01 (`data/film/voice_0a/3_82_01Jan-1001.m4a`). 4 (all of it) = New Recording 101 of 10:13 with four sentences from New Recording 103 of 10:15 (`data/film/voice_0a/4_101_with_103.m4a`; "Hello" is out; in the film the silence before "Here is the truth", at 53.0 s, gets longer, so that the rest of the game can run). 5 (all of it) = New Recording 108 of 10:21 with the last retakes, and "Two" from New Recording 115 of 10:28 (`data/film/voice_0a/5_108_with_115.m4a`; the slide's "Two" has to follow the longer text). 6 = New Recording 120 of 10:31, its last retake with one sentence from the second (`data/film/voice_0a/6_120_01Jan-1031.m4a`). 7 = New Recording 131 of 10:43 (`data/film/voice_0a/7_131_01Jan-1043.m4a`). 8 = New Recording 136 of 10:48 (`data/film/voice_0a/8_136_01Jan-1048.m4a`; the slide has to show a clear "2" when "two helped moves" is said, because it sounds like "to"). 9, out of the film since 1 January = New Recording 137 of 10:51 (`data/film/voice_0a/9_137_01Jan-1051.m4a`). 10 (both parts) = New Recordings 140, 144, 145, 146 and 147 of 10:54 to 11:03 (`data/film/voice_0a/10_140_144_145_146_147.m4a`; "What came out" starts at 44.0 s; brighter than the others in the highest sounds, so even out the tone at the end). 11 = New Recording 150 of 11:08 (third take of the last lines) with "It's like asking a computer if you should take a free piece" from 155 of 11:10 (`data/film/voice_0a/11_150_with_155.m4a`; the slide should not point at the last pawn when this is said). 12 = New Recordings 162, 163 and 164 of 11:19 to 11:21 (`data/film/voice_0a/12_162_163_164.m4a`; the second half, "It is only one part", starts at 75.0 s; the slides have to show "Strength Score", "FIDE" and "3 helped moves a game" when they are said, because they are hard to hear). 13 = New Recording 165 of 11:31 with two sentences from 167 of 11:34 (`data/film/voice_0a/13_165_with_167.m4a`). Credits = New Recording 166 of 11:33 (`data/film/voice_0a/credits_166_01Jan-1133.m4a`). **Every chapter is recorded.** **All of them are in the film since 1 January 2027**, with the tone evened out a little (`documentary_voice_even.py`) and every picture timed to the words (`documentary_cues.py`, then `documentary_film.py`). Next: the owner watches it in one go; maybe they film "Imagine it was yours" and the last lines of chapter 11. Check a take with `documentary_take.py`. The ones named next are only earlier takes (all kept in `data/film/takes`; among them 34 for 0b).** 0a: New Recording 73, already in. 0b: chosen, the New Recording 24 of 18:55 (the number was used before; cleaned with 8.0-8.45 and 0.6-20.4; it says "at this rating", the slide and the script say "level"). 1: chosen, New Recording 26 (cleaned with 10.95-11.7 and 0.6-33.65; new ending "a person like me … I don't think so.", to change on the slide and in the script). 2: "What a person would play" New Recording 30 of 19:05 (cleaned with 1.0-3.0 and 3.1-24.8) and "The papers" + "Allie" New Recording 31 (10.5-11.4 and 3.55-32.9), both checked and good, waiting for the owner's yes. To do: "Maia-3", "Why we needed them", 3. Copies of the good takes: `data/film/takes/`; then 4, "The heartbeat", and the rest. Slide times have to be matched again to the new voice.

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
