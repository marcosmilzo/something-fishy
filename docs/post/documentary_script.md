# The script to read
*Draft, 30 December 2026, before the final test. The plan and all sources: [documentary.md](documentary.md). Nothing is published without the owner's yes.*

**This is the plain version.** The same story in other voices: [funny](documentary_script_funny.md), [dry](documentary_script_dry.md), [serious](documentary_script_serious.md). Facts and numbers are the same in all of them.

**How to use it**
- Read aloud only the lines with a bar on the left. Everything else is a note.
- **[Square brackets]** are numbers and facts we only know after the test.
- One line is one breath. A short stop between lines, a longer one at *(pause)*.
- **Pictures:** [documentary_film.html](documentary_film.html), all in the order of this script. The picture waits at every step until you press the right arrow or the space bar.
- Chapters 0 to 8 and the bonus track can be recorded any day. Chapter 9 is a screen recording of the test. Chapter 10 and the ending come after it.

---

## 0. Two moves
*Picture: "Two moves". At the end, three seconds of "Seventeen doors".*

> It's the holidays. I have an interview with Chess.com to prepare. And Anthropic is giving me twice the usage until they're over.
>
> So what do you do?
>
> You try to teach a laptop to find chess cheaters.
>
> *(the two boards)*
>
> Two chess moves.
>
> A computer loves them both. For the machine, each one is the best move on the board.
>
> But look at the people. The move on the left: over 99 percent of players at this level would play it.
>
> The move on the right: under 1 percent.
>
> One of these two moves was whispered by a machine.
>
> *(pause)* Which one?
>
> You probably got it right. You just did, in five seconds, what the laptop has to learn.
>
> And at the end of this film, that laptop has to prove itself on 17 players that nobody has looked at. Not even me.
>
> We'll come back to those.

*On screen, small: "One example, chosen because it is easy to see. Percentages are estimates by a model of human play."*

---

## 1. The obvious idea fails
*Picture: "The obvious idea", first the left board, then the right one.*

> A free chess program on your phone plays better than the world champion.
>
> So online, cheating is easy. You look at your phone. You play its move.
>
> Chess sites close many accounts for this. But they say little about how they decide, or how often they are wrong.
>
> So here is the exercise: how far can you get with public games and one laptop?
>
> The first idea is obvious. Compare every move with the computer's move. If they match, that's suspicious.
>
> And it fails.
>
> Imagine your opponent leaves the queen hanging. You take it. The computer takes it. Your grandmother takes it.
>
> You all played the perfect move, and nobody cheated.
>
> Good players find good moves. That is what makes them good.
>
> So the question is not: was it a good move?
>
> The question is: how surprising is this move, for a person of this level?
>
> We are not the first ones to try. So before building anything, we looked at how others do it.

---

## 2. Two known methods
*Pictures: "The report", "A secret recipe", "Does it hold?", "One number among many", "The professor". The name Chess.com as plain text, never the logo.*

**The report**
> The first method starts with a scandal.
>
> September 4, 2022. Hans Niemann beats Magnus Carlsen, the world champion. The next day, Carlsen leaves the tournament. And Chess.com closes Niemann's account.
>
> Everybody asks why. So on October 4, Chess.com publishes 72 pages, to explain its decision.
>
> The report says he likely cheated in more than 100 online games. He had admitted some cheating, when he was younger, but not that much. For games over the board, it found no concrete statistical evidence.
>
> We don't judge that case. We were looking at something else in there: a number.

**A secret recipe**
> They call it the Strength Score. Zero to 150. It says how close somebody plays to the engine.
>
> The report shows it for many tournaments. It doesn't say how to calculate it.
>
> But those tournament games are public. So we had the questions and the answers. Only the recipe was missing.
>
> We tried about twenty. This one stayed. The best move earns everything. A move that is almost as good earns 78 percent. A small mistake, 29. Then take the average.

**Does it hold?**
> We built it on Niemann's tournaments. There it explains 74 percent of the ups and downs. That's easy to say about something you built yourself.
>
> So we froze it, and tried eleven other young top players from the same report. Firouzja, Gukesh, Praggnanandhaa, Keymer and more. 73 percent.
>
> Is it their exact recipe? We can't know. It gives similar numbers.
>
> And it says nothing about whether anyone cheated. Not Niemann, not the others.

**One number among many**
> The Strength Score is one part of how Chess.com looks for cheating. Only one. The report also talks about your own past, critical moments, the time you use, leaving the window, and experts who look at the case.
>
> So why rebuild it? Because if you understand one part, you can build on it.
>
> Alone, it has a weakness. An easy position gives everybody a high score. With pretend cheaters, it caught 12 percent.
>
> Then we added one question: what do honest players earn in the same kind of position? 44 percent.
>
> That is not a verdict. It is an extra layer, and anybody could put it on top of what they already have.

**The professor**
> The second method was built for exactly this job: finding cheaters. It comes from Ken Regan, a professor in Buffalo. When the world chess federation, FIDE, looks into a case like this, it relies on Regan's analysis.
>
> The idea is beautiful. Take the engine's value for every move. From that, and from your rating, calculate how often you should find the best move. Then count how often you really did.
>
> In the Niemann case, Regan checked some of the online games. The result: cheating in 32 to 55 of them. Over the board, no statistical evidence.
>
> And Regan says openly what the method can't do. One helped move per game? It won't see it. It needs about three, over a whole tournament.
>
> The formulas are in a paper. The program is not public, and neither are some of the details. So we rebuilt it, and where something was missing, we had to guess.
>
> Our version, on volunteers who really cheated: 79 percent. That means: show it one helped game and one honest game, and it picks the right one 79 times out of 100. To be fair, it was made for long games. We tested it on fast ones.

**What is missing**
> Two good methods. And they have something in common.
>
> Both know how good a move is. Neither knows how human it is.
>
> For that, we needed a machine that plays like us. Mistakes included.

---

## 3. Machines that play like us
*Pictures: "What a person would play", "The two papers", "Allie", "Maia-3", "Why we needed them". The terminals and formulas run by themselves; you explain them in words.*

**What a person would play**
> It turns out that such machines exist.
>
> Here is the same position as before. The model gives every move a chance. Three out of four players take the pawn.
>
> And the move that was really played? Under 1 percent.

**The two papers**
> Two research teams built machines like this. One is called Allie. The other is called Maia.
>
> Most chess programs learn to win. These two learned something else: to guess what the person in front of them will do next.

**Allie**
> You know how a chatbot works. It reads a lot of text, and it learns to guess the next word. The cat sat on the... mat.
>
> Allie does that with chess. A game is a sentence. A move is a word. The first Allie read 91 million games between people.
>
> This is what it learns from. It looks frightening, but it only says three things.
>
> Guess the move. Guess how long the person thinks. Guess who wins. And every time you are wrong, correct yourself a little.
>
> And Allie sees the clock. A move with two minutes left is not the same as a move with five seconds left.

**Maia-3**
> Maia looks at the board in another way. Every square asks: which other squares matter to me?
>
> Watch the queen. She looks at her own bishop, and at the rook that is attacking her. Nobody drew this by hand. These are the model's own numbers.
>
> And then there is my favorite part. The dial.
>
> Same board, same pieces. For a beginner, the best move here has a chance of 21 percent. Now we turn up the level... and for a very strong player it is 88.
>
> So a move can be suspicious for one person, and completely normal for another.

**Why we needed them**
> They were built to play like us. I use them backwards.
>
> The engine says: this is the best move on the board. Allie says: under 1 percent of players find it. Maia says: I agree.
>
> So for every move we ask one question. What fits better: a person with a computer, or just a person?
>
> That is all the math there is. One chance, divided by another.
>
> And I like one thing about this very much. We never showed it what a cheater looks like. It only knows people.

---

## 4. The heartbeat
*Pictures: "One game", then "A move, a game, a player". A soft knock for every move.*

> Now we can take a whole game and listen to it.
>
> Every move is one beat. Down means: this looks like a person. Up means: this looks like a computer.
>
> *(let it run, say nothing for a few beats)*
>
> Down. Down. A little up, that happens. And then...
>
> *(pause, the big bar)*
>
> Something changed.
>
> This is a real game. It comes from an experiment. Researchers asked volunteers to cheat, on purpose, and wrote down every hint they used.
>
> So here, for once, we can turn on the light and see the truth.
>
> *(the shaded part appears)*
>
> In exactly this stretch, 14 moves in a row, the player had help.

*On screen, small: "One example, chosen because it is easy to see."*

**A move, a game, a player**
> So this is the whole detector, in one picture.
>
> One move. We ask two questions. How likely is it with a computer? How likely is it for a person of this level? Divide the two, and you get one bar.
>
> One game. Add up the bars, in order. The order matters, because help often comes in rows.
>
> One player. Take the last 10 to 25 games, and make one number out of them.
>
> And then we only count: out of 279 honest players, how many score higher?

---

## 5. We fool ourselves
*Picture: "Four traps", five short parts, one for each trap and one for the honest player at the end.*

> At this point, the numbers looked very good. Too good.
>
> We were fooling ourselves. Four times.

**Trap one: robots**
> To know what is strange, you need to know what is normal. So we collected honest players.
>
> And some of our honest humans were not human. They were computer programs, playing under their own accounts.
>
> So we were measuring people against robots. And a normal player suddenly looked strange.

**Trap two: the stupid cheater**
> Then we needed cheaters to test on. So we made pretend ones: honest games, with some computer moves slipped in.
>
> We caught 98 percent of them. Amazing!
>
> *(pause)* No. Our pretend cheater was stupid. It played moves that no person would ever think of.
>
> When we made it behave like the real volunteers, we caught fewer than half.
>
> When a result looks fantastic, that is the moment to get suspicious. Of yourself.

**Trap three: our own answers**
> The third one is sneaky. The cheater and the detector were using the same computer analysis.
>
> That is like writing the exam and then grading yourself. One method caught 95 percent. We changed the analysis just a little, and it caught 25.
>
> So for the finished program, we also let the cheater use a completely different engine. On average, it noticed only 3 to 4 points less.

**Trap four: the best players**
> The fourth one would have hurt real people. Our two human models had a blind spot: the strongest players.
>
> From a rating of 2400, honest players found the best move more often than the models expected. 5 percent more, 9 percent more. It sounds small.
>
> But for our program, that looks exactly like help. It would have pointed at honest masters, for being good.
>
> So we measured the gap on hundreds of strong players, corrected it, and checked it on others.

**The honest player we would accuse**
> And then there is the strong player who opens a new account. Honest, just much better than the number next to the name.
>
> In our test, about half of them looked like cheaters.
>
> They did nothing wrong. Please remember them for the rest of this film.

**What we changed**
> After that, for the important tests, we wrote down what would count as success before we looked.
>
> That costs you a lot of nice ideas. What we tested, and what came out, is in the bonus track after the credits.

---

## Interlude. One laptop
*Picture: "One laptop", the dive. Short.*

> By the way, all of this ran here. One laptop.
>
> And with one rule: whatever we download gets checked before it runs. The programs of other people run in a locked room, without internet.
>
> It looked at 240 billion chess positions. That is about 44 hours of thinking, spread over a few days and nights.
>
> And I did not write the code by hand. I worked with an AI, Claude. It wrote the programs. I asked the questions, made the decisions, and stopped it when it went the wrong way.
>
> It made mistakes too. When we counted the computing time for this film, the first total was several times too high.
>
> So yes. We even had to check the behind-the-scenes.

*On screen: "44 hours: estimated from the 19 hours that were written down."*

---

## 6. The shoal
*Pictures: "Pawn to fish", "The shoal", "A tiny error".*

**The pawn**
> This is a pawn.
>
> Tip it over.
>
> Now it swims. From here on, every fish is a player.
>
> But when a computer whispers the move...
>
> *(pause)* ...it gets fishy.

**The shoal**
> These are 279 honest players, with their real scores. Well, honest as far as we can know: old accounts that were never marked.
>
> On the left, they play like people. The further right, the more it looks like help.
>
> At first, I had an alarm line here. Cross it, and you are suspicious. That is how most people imagine it.
>
> I took it out.
>
> Because a line turns a number into an accusation. And someone has to choose where the line goes.
>
> *(A tiny error)* Imagine a site with 29 million players. And a program that is almost perfect: it is wrong about one honest player in 10,000.
>
> That is 2,900 honest people, called cheaters.
>
> So now the program answers just one question. Out of all these honest players, how many look stranger than you?
>
> If it is 150, you are one fish in the crowd. If it is zero... then someone should take a closer look.
>
> And these are the volunteers, in the games where they had help. All of them leave the shoal.
>
> It looks great. But careful: we were looking at these people the whole time we built it. So that is not a fair test.

---

## 7. The ones that get away
*Picture: "The ones that get away". Leave the last number standing in silence.*

> Now the limits.
>
> We made pretend cheaters again, better ones this time. 25 games each, with help in about half of them.
>
> With help on two moves in a game, the net catches 75 percent.
>
> With help on one move, 23 percent.
>
> And with one move, chosen carefully...
>
> *(pause)* 4.
>
> 4 percent. A careful cheater swims straight through our net.
>
> You should know that before you trust it. And you should know it before you trust anyone who says they can always tell.

---

## 8. The night before
*Picture: "The night before", then a screen recording of the review document, [peer-review.md](../peer-review.md).*

> The night before the final test, we stopped building.
>
> We went through our own work from the start, as if somebody else had made it, and tried to break it.
>
> It was not an outside review. It was us, being as unfriendly to ourselves as we could.
>
> We found seven problems. We fixed what we could. And the rest is written down, for everyone to see.
>
> And then we closed it. From this moment on, nothing in the program changes anymore. Whatever happens tomorrow.

---

## 9. Seventeen doors
### Part 1: the launch
*Picture: "Seventeen doors", then a screen recording of the start.*

> Remember these?
>
> 49 volunteers agreed to cheat for science. We worked with 32 of them. The other 17, we locked away on the first day we had them, and we never looked.
>
> Why? Because everything else in this film, we could have fooled ourselves about. These 17, we can't.
>
> We have one attempt. And what counts as success is already written down.
>
> One. We show the program two games, one with help and one without. It has to pick the right one almost as often as before. Before, it was 88 percent. It may lose ten points, not more.
>
> Two. It has to leave honest games alone. At most one honest set may end up right at the top.
>
> If one of the two fails, we failed.
>
> My guess is **[your guess]** percent.
>
> *(pause, press the key)*
>
> And now... we wait.

*Fast forward: the hour in a few seconds. Clock, coffee, laptop.*

### Part 2: the guesses
*Picture: the replay. This part is live, so these are only starting lines. React freely.*

**Before the first player**
> It's done. Everything is computed, and nobody has seen the result.
>
> Before we look, it's our turn. We are going to guess first.
>
> The red arrow is what the computer would play. The bright one is what a person would most likely play. And on the right, the heartbeat. Up, computer. Down, person.
>
> Every player here has several games. Some with help, some honest. So we don't ask: is this a cheater? We ask: in which games was there help?
>
> Play along. Pause if you need to.

**At each slow moment**, pick one:
> Okay, wait. Would you have found that?
>
> Hmm. Only **[number on the screen]** percent play this.
>
> That's strange. But one strange move is not proof.

**Our guess**
> I say this one... and this one. The rest look honest to me. What do you think?

**What the program saw**
> Now the program. The number says how many of the 279 honest players look stranger than this game. A small number means: very unusual.

**The truth**
> Ready? Here is the truth.
>
> We got **[number]** percent right.

**After the last player**
> So that was us. Now the real question. Did the program pass?
>
> *(silence, open the file)*

---

## The ending
*Record the one that happened. If only one of the two conditions holds, it is ending B.*

### A: it held
> 88 percent on the players we knew. **[Result]** percent on people it had never met.
>
> And the honest games: **[number]** of **[number]** ended up at the top.
>
> It works on strangers. That was the test, and it passed.
>
> But these are 17 people, who were asked to cheat. That is not the same as proof against anyone.
>
> And remember the empty net. The careful ones are still out there.

### B: it did not hold
> 88 percent on the players we knew. On people it had never met, **[result]**.
>
> And the honest games: **[number]** of **[number]** ended up at the top.
>
> So it did not pass.
>
> This is exactly what the locked doors were for. Without them, this film would be telling you that it works.

### The last lines, for both
*These come after chapter 10, just before the credits. Picture: the water, one pale fish, going dark.*

> So can you catch a chess cheater with a laptop?
>
> Sometimes. The loud ones.
>
> But this program can only tell you where to look.
>
> *(pause)* It cannot tell you who cheated.

---

## 10. Where we were wrong
*Written after the reveal; this is the frame. Picture: the replay again, at the moves that fooled us.*

> Before we finish, I want to go back. Because we did not get everything right.

**Stop one: the helped game that looked most honest**
> This one looked completely normal. **[What we said, what the program said.]** But there was help, here. **[Which move.]**
>
> Why did we miss it? **[For example: the help came on moves that a person would find anyway.]**

**Stop two: the honest game that looked most suspicious**
> This one is worse. We would have pointed at an honest person. **[What fooled us.]**
>
> Imagine this was your game.

**Stop three: where we and the program disagreed**
> Here we said **[our guess]**, and the program said the opposite. **[Who was right, and what did the other one not see?]**

**Close**
> In the end, we were right in **[our percent]** percent of the games.
>
> Two or three games don't prove anything. They show what being wrong looks like.
>
> And no, we did not go back and fix the program. We promised not to.

---

## 11. Bonus track: what we tested, and why
*After the credits. Picture: "What we tested, and why", one idea at a time: why we tried it, what it could bring, what came out.*

> Still here? Good. These are the ideas that did not make it into the program. Each one had a good reason.

**Thinking time**
> People think longer when a move is hard. Someone waiting for a computer, less so. That could be a second witness, one that doesn't depend on the moves at all.
>
> And it's true. We found the pattern, and it held on players we had not used to find it. On its own it gets 69 percent. But on top of the moves it added nothing.
>
> That doesn't mean time is gone. Allie sees the clock at every move. So the program knows that a good move with five seconds left is something else than a good move with three minutes left.

**Playing style**
> Maybe everybody plays with a kind of fingerprint. Then you would notice when somebody else's moves appear in your games.
>
> The fingerprint exists. But it is faint. Out of 24 masters, we recognized 3. We had asked for 5.

**A sudden jump**
> When help starts, the level should jump. And you would only be compared with yourself, not with others.
>
> It did jump, for all 14 players we could check. But honest players also have good days and bad days. Only 9 of the 14 jumps were bigger than luck.

**Help after a shock**
> Something goes badly wrong, and the hand goes to the phone. Then we would know where to look.
>
> At first it looked strong. After a shock, help started 36 percent of the time. After a calm move, 15. But when we tested it properly, we could not confirm it.

**Better only when it counts**
> A strong player is better everywhere. A careful cheater is better only at the key moments. That difference could protect honest people on a new account.
>
> It helps. But it still pointed at 13 to 15 percent of the strong, honest players. Our limit was 10.

**Judged by the level you show**
> The rating can be wrong. So why not look at how strong you really play, and judge you by that?
>
> It protects strong players very well. But with one of our two models, it sees only 25 percent of the careful cheaters. We had asked for half.

**Both models must agree**
> Two witnesses are better than one. If both have to agree, fewer honest people get accused.
>
> But we lost about half of what one of them saw alone. So now we take the average.

### The critical moment
*Pictures: "The critical moment" and "One move can be enough". Real positions, three boards.*

**Which positions are critical?**
> One idea is not finished, and it's the best one we have left. The report from the beginning also says it looks at these moments.
>
> Look at the first board. You can take the queen. Everybody finds this. The move matters, but nobody needs help here.
>
> The second one. You are in trouble, and only one move holds. Most people play the other one, and the game is gone.
>
> *(pause, let people look)*
>
> The third. There is a move here that turns the game around. Under 1 percent of players find it.
>
> That is a critical moment: a position where a typical player of your level loses a lot.

**One move can be enough**
> Now think about a very strong player. That player doesn't need a computer for forty moves. Only for one.
>
> We measured it with pretend help. One move at the most critical moment is worth as much as three at random moments.
>
> So where should a detector look? We tried it: ignore everything, and judge only the three most critical moves of each game.
>
> With two careful moves per game, we noticed 18 percent before. And now, 60. For players above 2400 it goes from 22 to 68.
>
> So why isn't that the detector? Because it goes blind for the other kind, help in a long row of moves. Because among the strong players it also pointed at three honest ones out of 74, and that is too many. And because a cheater who picks the moment by feel, not perfectly, hides again.
>
> The program shows it next to the main score. It never decides anything. But if I continue, this is where I start.

**What is still open**
*Picture: "What is still open".*

> And there is a lot left, if you want to continue.
>
> What happens after a borrowed move? You get one brilliant idea, and then you have to play on alone. We had only 53 cases. Not enough.
>
> Do strong players really cheat at smarter moments? We saw no sign of it. But our volunteers can't tell us much about masters.
>
> Help from a chatbot. It may play more like a decent person than like an engine. We never tested if we would notice.
>
> Slower games. The world championships, as a test with the strongest honest players there are. And a page where you can try all of this yourself.
>
> If you try one of these, tell me.

---

## Credits, to show or to read
> The games with help come from ChessFraud, and from volunteers who agreed to take part. The human models are Allie and Maia-3. The code was written with an AI, Claude. The engine is Stockfish. The honest games come from Lichess. The chess pieces were drawn by Colin Burnett. Thank you.

*On screen: the exact credit lines from the [audit](../audit-before-publishing.md#credits-to-put-on-screen-and-in-the-description), and the full paper references as at the foot of the pictures.*
