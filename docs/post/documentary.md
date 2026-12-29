# The documentary: ideas, script outline, visuals
*Draft, 29 December 2026, before the final test. Nothing here is published without the owner's yes ([DECISIONS.md](../DECISIONS.md)). Results are provisional until the locked players are opened.*

**In one sentence:** one person, one laptop and an AI assistant try to find out whether you can tell, from the moves alone, that a chess player had help, and then bet everything on 17 players nobody has looked at.

**Moving visuals (draft):** open [documentary_frames.html](documentary_frames.html) in a browser, arrow keys change the scene. Stills are in [documentary_stills/](documentary_stills/).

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
About 20 minutes. Voice over moving pictures, no face. Lines in quotes are sample narration.

| | Chapter | What happens | Picture |
|---|---|---|---|
| 0 | **Two moves** (1 min) | Two boards. The engine loves both moves. Over 99% of players would play one, under 1% the other. "One of these was whispered by a machine. Which one?" Then the locked doors, for three seconds. "We'll come back to those." | scene 1, a flash of scene 8 |
| 1 | **The obvious idea fails** (2 min) | "Just compare with the engine." But when a queen is hanging, everyone plays the engine's move. A good move proves nothing. A *surprising* good move might. | scene 1 again |
| 2 | **Two machines that learned to be human** (3 min) | We need to know what a person would play. Meet Allie and Maia-3 ([below](#the-two-human-models)). | scene 2 |
| 3 | **The heartbeat** (2 min) | Every move pushes a line up or down. One real game: flat, flat, then it jumps. Then we light up the truth: in exactly that stretch the volunteer had help. | scene 3 |
| 4 | **We fool ourselves** (3 min) | Three traps, told as failures ([below](#our-mistakes-are-the-turning-points)). | new scene: honest shoal, one fish turns out to be a wind-up toy |
| 5 | **Ideas that sank** (2 min) | Thinking time, playing style, sudden jumps, cheating after a shock. Each sounded clever. | scene 6 |
| 6 | **The shoal** (2 min) | No alarm line, no verdict. Only: how many honest players look stranger than you? | scene 4 |
| 7 | **The ones that get away** (2 min) | 75%, 23%, 4%. "A careful cheater swims straight through our net. You should know that before you trust it." | scene 5 |
| 8 | **The night before** (1 min) | We check our own work from scratch, as if somebody else had made it. Seven problems. We fix what we can and write down the rest. | screen recording, the review document |
| 9 | **Seventeen doors** (5 min) | One attempt. What counts as success was written down before. Then one player at a time: replay, our call, reveal ([below](#the-finale-replay-our-call-reveal)). | scene 8, then the replay and the real recording |

### The finale: replay, our call, reveal
The owner's idea, 29 December. A working sample with three open players: [documentary_replay.html](documentary_replay.html).
1. **Replay.** The player's games run on the board. Before each move, two arrows: what the computer would play, what a person would most likely play. When the move played is the computer's and hardly any person's, the sign **"Suspicious?"** comes up. Slow at first, then faster and faster, until the games fly by. Before the one or two strangest moves of a game the film brakes, shows them slowly, and speeds up again.
2. **Our guess.** All games of that player side by side. We click the ones we think had help, before seeing what the program says.
3. **What the program saw.** Under each game: how many of the 279 honest players look more suspicious.
4. **Reveal.** The games light up one after the other: had help, or honest. Then the next player.

- **The reveal is per game, not per player.** Nearly all volunteers have both honest and helped games, so "cheater or not" would be the wrong question.
- **The sign can be wrong, and that is good drama.** On the open players it comes up in 44% of the helped games and in 7% of the honest ones (204 and 312 games, `documentary_replay.py`). It is for the picture only: the engine's first choice, which at most 5% of people would play. It never enters the score.
- **The call is ours, for the film.** Whether the final test is passed is decided only by the reading fixed before.
- Seventeen players in full would be too long: two or three at length, the rest in fast forward.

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

**On screen:** [documentary_papers.html](documentary_papers.html), four scenes: the two papers rise out of the water; Allie reads a game like a sentence and guesses the next move; Maia-3 looks at the squares, then a dial turns from beginner to master and the bars move (in the example the best move goes from 21% to 88%); why we needed both. The answers are the models' own, the dial position is picked because it is clear.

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
Counted by [documentary_compute.py](../../scripts/analysis/documentary_compute.py) from what is still on the disk, so these are **at least**. Scene 7 shows them as a dive.

| | |
|---|---|
| The computer | one laptop: Apple M4, 10 cores, 16 GB of memory |
| Deep engine searches | 800,000 |
| Positions the engine looked at for that | 240 billion (300,000 for each search) |
| Engine time | about 44 hours, **estimated** from the 19 hours that the programs wrote down |
| Answers from the human models | 2.0 million from Allie, 1.7 million from Maia-3 |
| Largest collection we drew games from | almost a million public Chess.com games |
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
- The game in scene 3 and the moves in scenes 1 and 2 were **picked because they are clear**. Say so on screen: "one example, chosen because it is easy to see".
- The percentages in scenes 1 and 2 are the **human models' estimates**, not a poll of players.
- "Marked account", never "cheater", for real accounts. No account names, no real person accused.
- Credit: [ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud) (CC BY 4.0, volunteers who agreed), Allie, Maia-3, Stockfish, Lichess. Chess pieces by Colin M.L. Burnett.
- Don't use logos of Lichess or Chess.com, or clips and music of others, without checking the rights.

## The look
*The owner does not like the first fish. Six other styles to choose from: [documentary_fish.html](documentary_fish.html).*

Everything happens under water. **Pale green = people, coral = an engine's help, amber = the one thing to look at.** Same colours as [our drawing of the score](../how-the-score-works.svg). The water gets darker as the film goes on, and the locked doors are the darkest place. Sound: low water, one soft knock for every move in the heartbeat scene, silence before the last key press.

| Scene | Real data in it |
|---|---|
| 1 Two moves, 2 What a person would play | real positions and estimates; in both the coral move was really helped |
| 3 One game | one real helped game, 35 moves, 14 helped ones in a row |
| 4 The shoal | real scores of 279 honest players and 11 helped sets of the open volunteers; five are drawn at the edge because they lie far outside |
| 5 The ones that get away | results of `review_detection.py` |
| 6 Ideas that sank | [detector-design.md](../detector-design.md) |
| 7 One laptop | `documentary_compute.py` |
| 8 The seventeen | 32 open, 17 locked |

## To record on 30 December, because it happens once
1. Start the **screen recording before anything else** (Shift-Command-5, whole screen, microphone on).
2. Say aloud what you expect, as a percentage, before the key is pressed.
3. Film the hands on the keyboard and the laptop with the phone: no face needed.
4. Let the recording run until the result is on screen, first reaction included.
5. Afterwards, one minute of voice: what did it feel like?

## Still to make
- The two endings, after the result.
- The new fish in all scenes, once chosen, and the wind-up toy among them (chapter 4).
- The full narration, in the owner's own words.
- Saving the scenes as video files: record the screen, or a small program for it.
