# Can you tell when a chess player gets help from a computer?

*Draft, updated 30 December 2026, with the final test. The version with methods and full numbers is [technical.md](technical.md).*

A free chess program on a phone plays better than the world champion. So online, anyone can cheat: look at the phone, play its move. Sites close many accounts for this, but they publish little about how they decide, or how often they are wrong.

We wanted to see how far you can get with public data and one laptop. This is what we tried, why, and what came out.

**The short version**
- Our best method compares each move with what a real person of that level would play. It works better than the older methods we tested.
- Someone who gets help on most moves is fairly easy to spot. Someone who gets help on one move in ten still escapes more often than not, even over 50 games.
- The finished tool gives a score and says how many of 279 honest players scored higher. It draws no line and calls nobody a cheater.
- Nothing here is proof against a person. A score can only say: look closer.

## The basic problem
Good players often play the computer's move, simply because they are good. And some moves are so obvious that everybody finds them. So "he played the best move" tells you little.

The useful question is: **how surprising is this move for a person of this level?** Finding one deeply hidden move says more than finding ten obvious ones.

## How we tested
To know whether a method works, you need games where you know the truth. Two kinds helped us:

- **Real help.** Researchers let 49 volunteers cheat on purpose in online tournaments, and recorded every hint they used. The data is called ChessFraud. We work with 32 of these players. The other 17 stayed locked away for one final test.
- **Honest games.** Thousands of games from Lichess, a free chess site, by players with old accounts that were never flagged. We cannot be certain that all of them are honest.

We give each game a score. Then we ask: if you pick one helped game and one honest game at random, how often does the helped one score higher? **50 out of 100 is a coin flip, 100 is perfect.**

For the important tests we wrote down what would count as success before looking at the result. Otherwise it is easy to fool yourself.

## What we tested

### 1. "Cheaters play like the computer"
**Why:** it is the classic idea, and the one to beat.
**Result:** partly true. Counting how often someone plays the computer's first choice gives 76 out of 100. The best of the older-style scores, which looks at how good each move is compared with what is normal in that position, gives 81. But for games with only a little help it falls to 58, not much better than a coin flip.

### 2. "Knowing what a human would play helps"
**Why:** a hidden move should count more than an obvious one. There are now programs trained on millions of human games that predict what a *person* would play, not what is best. We used two of them, Allie and Maia-3.
**Result:** yes, and this is our best result.

| How well it separates helped from honest games | Any help | Only a little help |
|---|---:|---:|
| Coin flip | 50 | 50 |
| Best older-style score | 81 | 58 |
| **Our method with a human model** | **90** | **73** |

It learned nothing from cheaters. It only knows what people normally play and what the computer recommends. When we set the alarm so that about 1 in 100 honest Lichess games would trigger it, it raised no alarm on 200 honest games from the experiment, and caught about half of the helped ones. Of the games with only a little help, it caught one in ten.

### 3. "The human models are fair to honest players"
**Why:** if a model thinks people are worse than they are, honest good players look like cheaters. That is the worst mistake a method like this can make.
**Result:** we checked on about 1,000 players the method had not seen. For fast games, Allie is right for players rated up to about 2400. Above that, both models expected too little of people, so honest strong players would have looked suspicious. We collected games of 381 more strong players and built a correction. On strong players it had not seen, the expectations are now right.

### 4. "People cheat at the moments that matter most"
**Why:** a smart cheater would not ask for help on every move, only when it counts.
**Result:** true, but the effect is small. Help started at 16 of 100 ordinary moments and at 20 of 100 very important ones. We also expected stronger players to choose their moments better. We found no sign of that.

**So what would a cheater gain by choosing well?** We gave honest players pretend help on one move per game. At the most important moment, that one move was worth as much as help on three random moves. The good news: someone who always picks the most important moment is also easy to spot, if we look exactly there. After 50 games we noticed 88 to 94 of 100, against 21 to 41 when every move counts the same. But a careful cheater who only roughly senses the right moment, once per game, still escapes about 9 times in 10.

At first it looked as if help started more than twice as often right after things went badly wrong. When we tested it properly, little was left. Not confirmed.

### 5. "Thinking time gives cheaters away"
**Why:** people think longer when a move is hard. Someone who waits for a computer may not.
**Result:** the pattern is real. Helped players slow down less when a move is hard. But the clock alone gives only 69 out of 100, and as an extra score it added nothing to our best method. The clock is not gone, though: one of our two human models, Allie, sees the time left at every move.

### 6. "Helped players make fewer mistakes than they should"
**Why:** everyone goes wrong in difficult positions. Someone who never does is unusual.
**Result:** true. At difficult moments, helped moves lost only about a quarter of what we would expect from a person. On its own this gives 77 out of 100.

### 7. "Compare players with their own past"
**Why:** a sudden jump in strength looks suspicious, whatever the player's level.
**Result:** mixed. In the experiment it did not help, and it made things worse for people who always cheat, because their past looks just as strong. But that experiment lasted only two evenings.
So we also followed 28 honest players over ten months. Their play showed no clear change from month to month. That is encouraging: a big change would stand out. A small one could still hide in the luck.

### 8. "With enough games, even a little help shows"
**Why:** one game is often too short to say anything.
**Result:** partly, and our new method helps a lot. We took honest games and secretly added help from a certain date, copying how real helpers behaved:

| Moves with help | Games with help | Older-style score notices | **Our method notices** |
|---|---:|---:|---:|
| One in four | 20 | 16 to 69 of 100 players | **84 to 97 of 100** |
| One in ten | 50 | 0 to 10 of 100 | **29 to 49 of 100** |

There are two numbers because we copied the helpers in two ways. So help on one move in four shows after about 20 games. Help on one move in ten still slips through more often than not.

### 9. "Can we rebuild Chess.com's secret score?"
**Why:** Chess.com has a "Strength Score" that says how strongly someone played. They published results, but not the formula. In 2022 they released a report about the grandmaster Hans Niemann with many of these scores. We used it to test our formula, not to judge him.
**Result:** a simple formula gets close. Each move earns points, and nearly-best moves earn nearly full points. It explains about 74% of the differences between Niemann's tournaments. Without changing anything, it explains 73% for 11 other top players. So the score can largely be rebuilt. We cannot know whether it is their exact formula.
On its own, such a score is a poor cheating detector: easy positions give everyone a high score.

## The finished tool
You give it a player's games. It scores every move, reads each game in order, adds up the games, and gives one number. Then it simply counts: how many of 279 honest players scored higher over about as many moves?

We first used a fixed alarm line, set to go off for 1 honest player in 100. We dropped it: any such line is a choice, and it turns a number into an accusation.

**What it notices.** We added pretend help to honest players' games. This is how many then rank among the top 1 in 100:

| Pretend help, 25 games, half of them with help | Noticed |
|---|---:|
| Two moves per game at the key moments, without care | 75% |
| One move per game at the key moments, without care | 23% |
| One move per game at the key moments, only moves a person could find | 4% |

So heavy help stands out, and a careful cheater with one move per game stays invisible.

**It also works elsewhere, within limits.** Help from a different chess program is noticed nearly as well. In slower (rapid) games it works too, but notices less.

## Mistakes that taught us something
- **Computers hid among our "honest humans".** Some accounts were programs, not people. Before we removed them, a player's normal results looked suspicious. Now we check first who is in the honest group.
- **A very strong player on a new account can look like a cheater.** Our main score says "better than this rating", not "had help". Comparing important moments with ordinary ones helps, but not enough: with real strong players shown 400 points too low, our main score flagged about half of the accounts, the comparison 13 to 15 of 100. That is still too many. We have since tried judging each player at the level they actually show: then only 1 to 6 in 100 such strong players are flagged. One of our two models still notices more than half of the careful cheaters that way, the other only a quarter, so it is not good enough yet.
- **Fake cheaters are too easy to catch.** If the pretend cheater uses the same computer analysis as the detector, one method caught 95 of 100. With a slightly different analysis it caught 25. We fell for a version of this ourselves: our first pretend cheater chose moves no person would think of, and we "caught" 98 of 100. With realistic help it was 29 to 49.

## What we do not know yet
- Our best result comes from only 30 volunteers, who were *told* to cheat. Real cheaters may behave differently.
- They used the same family of chess program as our detector. We tried one other program: a little harder to notice, not much.
- Someone who has cheated for a long time already has a higher rating, so good moves surprise us less. We have not measured how much that hides.
- We tested mostly fast games of 3 to 5 minutes per player.
- New players and fast improvers can score high without cheating. No score from this tool is enough to accuse anyone.

## The final test
Once, and only once, we opened the 17 locked players. What counts as success was written down before.

- **Shown one game with help and one without, the tool picks the right one 87 times out of 100.** On the players we knew it was 88. We had asked for at least 78.
- All 7 people with enough helped games ended up at the very top.
- **1 of 8 people judged on honest games ended up there too.** We had allowed one.

So it passed, with nothing to spare on the honest side. That one honest person had 16 normal games and 3 very strange ones, and three were enough. It is a good reminder of why this tool must never accuse anyone.

## Thanks to
The authors of [ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud), [Allie](https://github.com/y0mingzhang/allie) and [Maia](https://github.com/CSSLab/maia3), the [Lichess open database](https://database.lichess.org/), the makers of Stockfish, and Ken Regan, whose papers started much of this field.
