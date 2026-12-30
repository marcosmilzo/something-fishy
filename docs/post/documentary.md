# The documentary: ideas, script outline, visuals
*Draft, 30 December 2026, before the final test. Nothing here is published without the owner's yes ([DECISIONS.md](../DECISIONS.md)). Results are provisional until the locked players are opened.*

**In one sentence:** one person, one laptop and an AI assistant try to find out whether you can tell, from the moves alone, that a chess player had help, and then bet everything on 17 players nobody has looked at.

**The script to read, part by part (first draft):** [documentary_script.md](documentary_script.md).

**Moving pictures (draft):** open [documentary_film.html](documentary_film.html) in a browser. All pictures are in the order of the story, with a timeline on the left. The picture waits at every step: space = pause or go on, right = next step, left = back, down = next picture, T = timeline, S = run through, F = full screen. The buttons appear when the mouse moves.

## Four ways to tell it

| | Idea | Strong because | Weak because |
|---|---|---|---|
| **A** | **Seventeen locked doors.** The journey as a mystery. The locked players appear in the first minute and are opened in the last | real suspense, and nobody knows the ending, us included | needs patience: the pay-off comes late |
| **B** | **Can you spot it?** The viewer is the detector: two moves, which one had help? | the viewer plays along from second one | a game, not a story; wears out after a few rounds |
| **C** | **The one that gets away.** Told from the cheater's side: each time we improve, the pretend cheater gets smarter | a duel, easy to follow | could look like instructions for cheating |
| **D** | **One laptop.** A diary in the style of an AI-training video: try, fail, laugh, try again | honest and technical | without a mystery, it is a list of attempts |

**My recommendation: A, opened with B's game, with D as short inserts.** C becomes one chapter, telling that careful cheaters escape but not giving a recipe.

What we borrow, as far as articles about them tell (I could not watch the videos):
- **Wirtual:** an investigation told as a mystery. His film on slowed-down Trackmania runs follows one odd detail in the replay data until it explains everything ([PC Gamer](https://pcgamer.com/cheating-allegations-catch-up-with-some-of-trackmanias-fastest-drivers), [Kotaku](https://kotaku.com/trackmania-cheating-scandal-is-utterly-fascinating-1846960428)).
- **Yosh:** the failures are the story, and the limits are said aloud at the end ([PC Gamer](https://www.pcgamer.com/uk/one-mans-years-long-quest-to-train-an-unbeatable-trackmania-ai-may-have-finally-crossed-the-line/), [GamesRadar](https://gamesradar.com/it-took-3-years-to-build-an-unbeatable-racing-ai-for-the-wildest-driving-game-in-the-world)).

**Titles to try:** *Something Fishy* · *17 Players I Was Not Allowed to Look At* · *Can You Catch a Chess Cheater With a Laptop?*

## The story, chapter by chapter
About 15 minutes with the bonus parts. Voice over moving pictures, no face. The words: [documentary_script.md](documentary_script.md).

| | Chapter | What happens | Picture |
|---|---|---|---|
| 0 | **Two moves** | The holidays, then two boards one after the other. The computer loves both moves; over 99% of players would play one, under 1% the other | "Two moves" |
| 1 | **The obvious idea** | Compare with the computer? Three players of three levels play its move, and so does everybody else | "The obvious idea" |
| 2 | **Machines that play like us** | We need to know what a person would play. Allie and Maia-3 ([below](#the-two-human-models)) | "What a person would play" to "Why we needed them" |
| 3 | **The volunteers** | Where the games with help come from, who the honest players are, and what the fish and the colours mean | "The volunteers" |
| 4 | **The heartbeat** | The detector in one picture. Then one real game: what each move measures, and its bar. Then the truth: 14 moves in a row with help | "A move, a game, a player", "One real game" |
| 5 | **We fool ourselves** | Four traps, told as failures ([below](#our-mistakes-are-the-turning-points)) | "Four traps" |
| 6 | **One laptop** | The computing, and who wrote the code | "One laptop" |
| 7 | **The shoal** | No alarm line, no verdict, and why | "The shoal", "A tiny error", "2,900" |
| 8 | **The ones that get away** | 75%, 23%, 4% | "The ones that get away", "4%" |
| 9 | **The night before** | We check our own work. Seven problems | "The night before" |
| 10 | **Seventeen doors** | What was fixed before, and what came out. The reveal only if it was recorded ([below](#the-finale-replay-our-call-reveal)) | "Seventeen doors" |
| 11 | **Where we were wrong** | Two or three stops ([below](#the-review-after-the-finale)), then the last lines | "Where we were wrong" |
| 12 | **Bonus: two known methods** | The Strength Score from Chess.com's report, and Ken Regan's method: what is public, what we had to guess, what a layer on top brings | "The report" to "The professor" |
| 13 | **Bonus: what we tested, and why** | Each idea: why, what it could bring, what came out. Then the critical moment and what is still open ([below](#bonus-track)) | "What we tested, and why" to "What is still open" |

### The finale: replay, our call, reveal
The owner's idea, 29 December. A working sample with three open players: [documentary_replay.html](documentary_replay.html).
1. **Replay.** The player's games run on the board, next to a row of bars: up is like a computer, down is like a person. The first two moves of the first player are slow and explain it: two arrows (what the computer would play, what a person would most likely play), then the bar. After that the games fly by. **Twice per player** the film brakes, at the two strangest of the engine's moves in all his games, with the share of players who would play them.
2. **Our guess.** All games of that player side by side. We click the ones we think had help, before seeing what the program says.
3. **What the program saw.** Under each game: how many of the more than 250 honest players look stranger.
4. **Reveal.** The games light up one after the other: had help, or honest. Then the next player.

- **The reveal is per game, not per player.** Nearly all volunteers have both honest and helped games, so "cheater or not" would be the wrong question.
- **The braking gives nothing away.** It happens for every player, honest games included, and players and games are drawn at random without looking at the truth. It never enters the score.
- **The call is ours, for the film.** Whether the final test is passed is decided only by the reading fixed before.
- Seventeen players in full would be too long: two or three at length, the rest in fast forward.

### The review after the finale
Filled in after the reveal; it explains and changes nothing, because the detector is closed.
- **Which games to stop at:** the helped game that looked most honest, the honest game that looked most helped, and a game where our guess and the program disagreed. Chosen by these rules, not by taste.
- **What to ask at each:** which moves fooled us? Was the help rare, or on moves a person finds anyway? Did an honest player know the opening or simply have a very good day? Did we fall for the same thing as the program?
- **Who was better,** we or the program, as a percentage of games, and what we saw that it did not.
- Two or three games explain a mistake; they do not prove a pattern. Say so.

### Bonus track
Every idea with what we hoped and what came out. Source: the table in [detector-design.md](../detector-design.md).

| Idea | What came out |
|---|---|
| Thinking time | the pattern is true (69% alone); as an extra score it adds nothing to the moves. **The clock stays in:** Allie sees the time left at every move |
| Playing style, as a fingerprint | too faint: 3 of 24 masters recognised, 5 needed |
| Help starts right after a shock | not confirmed |
| When worse, help starts where the choice matters most | too small to tell from luck |
| Only the 3 most critical moves of each game | **still open, the best next step:** notices careful helpers far better, misses help in a long row of moves |
| Better only when it counts | flags 13 to 15% of strong honest players |
| Judge by the level shown, not by the rating | protects strong players, but sees only 25% of careful cheaters |
| A sudden jump in strength | luck alone makes jumps almost as large |
| Points above expected, as the main score | good (81%), but the move evidence is better (90%) |
| A fixed 1% line | replaced by simply counting honest players |
| Both models must agree | loses about half of what one alone notices |

**Still open, for whoever wants to go on:** does the plan continue after a borrowed move (only 53 usable cases so far)? Do strong players cheat at more critical moments? The world championships as very strong honest players, rapid games in the command, one player's personal style, and a page with the four tools.

**Added on 29 December, after reading all notes again for work the film did not mention:** the strongest players were better than our models thought (trap four), the test with a different engine, why a tiny error is huge (29 million players is an example; the size comes from [chesscom-critique.md](../chesscom-critique.md)), the safety rule, and help from a chatbot as an open question. Left out on purpose: our own numbers on Niemann's games, because the film judges nobody; everything measured on Chess.com's games ([audit](../audit-before-publishing.md)).

**Where it stands** (the owner's wishes, 30 December): the tested ideas appear once, here, each with its reason. The Strength Score and Ken Regan have their own part just before. The critical moment stays here, as the next step.

### Two endings
What counts as success was fixed before opening: the program must tell helped from honest games at most 10 points worse than on the players we knew, and at most one honest player may stand out ([final_test.py](../../scripts/analysis/final_test.py)).
- **If it holds:** the games light up as we called them, player after player. "It works on people it has never met. That is not the same as proof against anyone." Close on chapter 7's empty net.
- **If it fails:** the games light up and the colours are mixed. "This is what the locked doors were for. Without them, I would be telling you it works." Then what we learned.
- **Last line for both:** "It can tell you where to look. It cannot tell you who cheated."

## The two human models
**The problem.** Stockfish, the engine, knows the best move. It has no idea what a *person* would do. Without that, every good player looks like a cheater.

**The trick.** Don't teach a machine to win. Teach it to guess what the human in front of it plays next, mistakes included. Both models do this, by watching huge numbers of real games and guessing the next move over and over.

| | **Allie** | **Maia-3** |
|---|---|---|
| Made by | Yiming Zhang and colleagues, first at Carnegie Mellon University ([paper](https://arxiv.org/abs/2410.03893)) | The CSSLab at the University of Toronto and colleagues ([paper](https://arxiv.org/abs/2605.19091)) |
| Why | Its maker found the moves of chess bots "bizarre and incomprehensible" ([CMU](https://www.cs.cmu.edu/news/2025/allie-chessbot)) | To foresee people's moves at any level, not to play as strongly as possible ([model card](https://huggingface.co/UofTCSSLab/Maia3-79M)) |
| How it learned | Like a chatbot learns text: a game is a sentence, a move is a word, guess the next word. The first Allie read 91 million Lichess games ([CMU](https://www.cs.cmu.edu/news/2025/allie-chessbot)). We use the newer Allie 2.2, trained in 22 hours on 8 large graphics processors ([its description](https://huggingface.co/yimingzhang/allie-2.2)) | It looks at the 64 squares and how they relate, plus the last moves. Lichess blitz games from January 2023 to July 2025, all levels in equal share; the number of games is not stated |
| What it is told | The game so far, both ratings, **the clock** | The position, the last moves, both ratings, no clock |
| Names the exact move a person played (our test, 16,350 new blitz positions, [allie-test.md](../allie-test.md)) | 60.5% | 58.2% |

**Why it mattered to us**
1. **It turns "good" into "surprising".** Same engine praise, but over 99% against under 1%. That difference is our whole detector.
2. **It judges you at your own level.** A move that is normal for a master is strange for a beginner. The rating goes in, so the expectation changes with it.
3. **We never had to teach it what a cheater looks like.** It only knows people. Whatever does not look like people stands out, and there is no list of cheaters it could have learned wrongly.
4. **Two are better than one opinion.** Different makers, different designs, different training. Our score is the average of both, so one model's odd idea counts only half.
5. **They were wrong about the strongest.** From a rating of 2400 up, honest players found the best move more often than either model expected: 5% (Allie) and 9% (Maia-3) more. Uncorrected, honest masters would have looked suspicious. We measured the gap and corrected it ([correction-layer.md](../correction-layer.md)).

**On screen:** [documentary_film.html](documentary_film.html), "The two papers" to "Why we needed them", with the full references at the foot. The two papers rise out of the water. Allie reads a game like a sentence, with the formula it learns from. Maia-3 lights up the squares that matter to a piece (its own attention at rating 1600, averaged over all layers and heads), then a dial turns from beginner to master (in the example the best move goes from 21% to 88%). Last, why we needed both, with our own formula. Black terminals show short pieces of their real code, with the source. The formulas for learning and for the rating are the papers' own; the attention formula follows the Maia-3 paper's description and its code. The example positions are picked because they are clear.

**A surprise worth telling:** the better guesser was not the better detective. Allie foresees people more accurately, yet alone it did not catch help any better than Maia-3. How we *used* the guess mattered more.

## Our mistakes are the turning points

| What went wrong | In numbers | What it taught us |
|---|---|---|
| **Robots among the honest humans.** Some "honest" accounts were computer programs | | check who is in the honest group before anything else |
| **Our pretend cheater was too stupid.** It played moves no person would think of | caught 98%, with realistic help 29 to 49% | a great result is a reason to be suspicious of yourself |
| **Same engine on both sides.** Cheater and detector used the same analysis | one method: 95%, with a slightly different analysis 25% | never test yourself with your own answers |
| **A strong player on a new account** looks like a cheater | about half were flagged | "better than the rating" is not "had help" |
| **An alarm line** at the strangest 1% | dropped | the owner's call: a count of honest people, not a verdict |
| **A wrong total for this very film.** The first count of computing time was several times too high: a program's running totals were added up again and again | corrected | even the behind-the-scenes numbers get checked |

Sources: [simple.md](simple.md), [detector-design.md](../detector-design.md), [peer-review.md](../peer-review.md).

## Behind the scenes: one laptop
Counted by [documentary_compute.py](../../scripts/analysis/documentary_compute.py) from what is still on the disk, so these are **at least**. "One laptop" shows them as a dive.

| | |
|---|---|
| The computer | one laptop: Apple M4, 10 cores, 16 GB of memory |
| Deep engine searches | 800,000 |
| Positions the engine looked at for that | 240 billion (300,000 for each search) |
| Engine time | about 44 hours, **estimated** from the 19 hours that the programs wrote down |
| Answers from the human models | 2.0 million from Allie, 1.7 million from Maia-3 |
| Space on the disk | 4.2 GB, data and models together |
| Programs written | 285, about 19,000 lines, tests included |
| Time | first saved step on 21 December 2026; final test on 30 December |

**The technical pieces, in one line each**
- **Engine (Stockfish):** calculates millions of futures and says which move is best, and by how much.
- **Human model:** says which move a person of this level would play, and how likely.
- **Evidence:** how much better the move fits "someone with an engine" than "a person of this level". Obvious moves count for almost nothing.
- **Score:** the evidence added up, over the newest 10 to 25 games.
- **The count:** how many of 279 honest players scored higher over about as many moves. No threshold, no verdict.
- **Locked players:** data we refuse to look at, so that we cannot fool ourselves.
- **The safety check:** everything downloaded is read for what it does before it may run, and other people's programs run without internet.
- **The assistant:** the code was written with an AI, Claude. The owner asked the questions, made the decisions and stopped the wrong turns. Worth saying openly.

## What may be said, and how
- **Provisional, from the 32 players we knew:** shown one helped and one honest game, the program ranks the helped one higher 88% of the time (range 83 to 92%). All of the helped sets stood out among honest players, none of the honest sets did at the strictest level. These are small groups and the program was built with them: **the locked players are the real test.**
- **Pretend cheaters** (help we added ourselves, 25 games, half with help): 75%, 23% and 4%. Say "pretend" every time.
- The game in "One game" and the moves on the first boards were **picked because they are clear**. Say so on screen: "one example, chosen because it is easy to see".
- The percentages on the first boards are the **human models' estimates**, not a poll of players.
- "Marked account", never "cheater", for real accounts. No account names, no real person accused.
- Credit: [ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud) (CC BY 4.0, volunteers who agreed), Allie, Maia-3, Stockfish, Lichess. Chess pieces by Colin M.L. Burnett.
- Don't use logos of Lichess or Chess.com, or clips and music of others, without checking the rights.

## The look
**The fish is a pawn lying down:** its foot is the tail. With a computer's help it turns red and grows fins. The other styles we tried: [documentary_fish.html](documentary_fish.html).

Everything happens under water. **Pale green = people, coral = an engine's help, amber = the one thing to look at.** Same colours as [our drawing of the score](../how-the-score-works.svg). The water gets darker as the film goes on, and the locked doors are the darkest place. Sound: low water, one soft knock for every move in the heartbeat scene, silence before the last key press.

| Picture | Real data in it |
|---|---|
| Two moves, What a person would play | real positions and estimates; in both the coral move was really helped |
| The obvious idea | three real moves from three volunteers, without help |
| The volunteers | the ChessFraud paper; our honest Lichess players |
| The report to The professor | the report, the FIDE decision, the 2013 paper; our own tests in [strength-score.md](../strength-score.md) and [detectors-test.md](../detectors-test.md) |
| One real game | one real helped game, 35 judged moves, 14 helped ones in a row; the two chances behind every bar |
| A move, a game, a player | a real move, a real game and nine real games, from different volunteers |
| Four traps | the results behind the table of mistakes above; the fish are drawings |
| One laptop | `documentary_compute.py`: all the work done, side checks we don't show included |
| The shoal | real scores of 279 honest players and 11 helped sets of the open volunteers; five are drawn at the edge because they lie far outside |
| A tiny error | arithmetic: 29 million × 1 in 10,000 |
| The ones that get away | results of `review_detection.py` |
| Seventeen doors | 32 open, 17 locked |
| What we tested, and why; What is still open | [detector-design.md](../detector-design.md) and the notes linked there |
| The critical moment, One move can be enough | [critical-moments.md](../critical-moments.md), [player-score.md](../player-score.md) |

## To record: screen recordings only
**The slides need no recording:** [documentary_videos.swift](../../scripts/analysis/documentary_videos.swift) saves each one as a video in `data/film/`, with 3 seconds of waiting at every step. Run it again after a slide changes. What follows is only for the reveal.

The test itself ran on 30 December in the background, without filming. Its result stays unopened.
1. Start the screen recording (Shift-Command-5, whole screen, microphone on).
2. Player by player: replay, our guess, what the program saw, reveal. Two or three players in full.
3. Then the overall result: open the file.

If it is not recorded, the film tells the result over "Seventeen doors".

## Still to make
- The two endings, after the result.
- The review chapter, after the result.
- The replay page for the locked players: ready and rehearsed on 28 open players, made on the day with one command ([NEXT.md](../NEXT.md)).
- The script's gaps: chapters 10 and 11, after the reveal. Other voices are kept for ideas: [plain](documentary_script_plain.md), [funny](documentary_script_funny.md), [dry](documentary_script_dry.md), [serious](documentary_script_serious.md), [diary](documentary_script_diary.md).
- Saving the scenes as video files: record the screen, or a small program for it.
