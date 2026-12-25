# Cheating with a chat assistant: the Lacy case (December 2026)

Read on 2026-12-25 with `read_page.py --list scripts/analysis/llm_cheating_pages.txt`. News reports from the same week: details may still change.

## What happened
On 21 December 2026 the streamer Lacy played the streamer Jynxzi on Chess.com while live. Jynxzi opened Lacy's stream and saw **a message next to the board telling him to move his bishop, and why**.
Lacy said it was his "coach on Chess.com". His account was then closed for breaking the Fair Play Policy ([Dexerto](https://www.dexerto.com/twitch/lacy-banned-from-chess-com-after-jynxzi-catches-him-openais-skydive-to-cheat-3438610/),
[Asian Inquirer](https://asianinquirer.com/news/entertainment/lacy-banned-chess-com-jynxzi-openai-skydive-cheating/)). Search results also mention his claim that the game was unrated and that he was exposing a weakness; we did not verify that.

**He was caught by his opponent's eyes, not (as far as anyone has said) by an algorithm.** We found no Chess.com statement on how the account was closed.

## The mechanism
The tool was **OpenAI's Skydive**, released on 14 December 2026 inside the ChatGPT desktop app. From [OpenAI](https://openai.com/index/meet-skydive/) and its [help page](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows):

1. It receives **live video of the whole screen**, so it sees the board. No chess notation, plug-in or browser extension is needed.
2. The user asks by voice or keyboard.
3. The language model (OpenAI's speed test names GPT-6.1 Terra) picks a move. **No chess engine is involved**, unless the user asks it to open one.
4. It answers in one of two ways:
   - **Adviser:** text or drawings laid over the screen, and the person moves the piece. This is what the reports describe for Lacy.
   - **Player:** it moves the mouse and clicks by itself. OpenAI says it can do this in general; we found no report of Lacy using it this way.

**Speed:** OpenAI gives only relative numbers (17 to 26 times faster than its older tool). A third-party test quoted in search results measured about half a second from screen change to click. Open-source copies appeared within a day.

**Strength:** one independent [test](https://www.lesswrong.com/posts/uhibDBDB8jGS4z5uC/the-best-blindfold-chess-player-doesn-t-think) put the same model at about **1915** without a board or reasoning, with 3 illegal moves in 1,300. It is one blog's estimate, in notation, not through Skydive.
Most other models could not finish a game properly. An older [benchmark](https://arxiv.org/html/2512.01992v1) (2025) gave a then-strong model only 758. So quality is mediocre but improving quickly, and already far above most casual players.

## Why this is hard for today's methods
| Signal | Against Stockfish help | Against this |
|---|---|---|
| Agreement with the engine | Strong | Weak: a 1900-level move is an ordinary human move |
| Maia, Otter: "would a human play this?" | Strong | Weak if we ask "any human", useful if we ask "a human **of this rating**" |
| Leaving the browser window | Often visible | Possibly nothing: the advice floats over the board. **To be tested** |
| Time per move | Useful | Probably useful: asking, waiting and reading take time whatever the position |
| Comparison with the player's own past | Useful | Probably the best signal |

## How we could detect it
1. **Does the level fit the account?** Estimate the strength shown by the moves (Regan's IPR, or which Maia level fits best) and compare it with the rating and the player's past. First test in [detectors-test.md](../detectors-test.md).
2. **A third suspect.** Today we compare "honest human" with "engine user". Add "assistant user": ask a few language models for their move in the same positions and measure how much better they explain the player's moves than Maia at his rating.
   Moves that a 900 player and Stockfish both reject, but a language model likes, would be the fingerprint.
3. **Typical mistakes.** Language models may lose track of the board, especially in long games and unusual positions. A player who is 1900 in normal positions and suddenly blunders like a beginner in strange ones would stand out. A hypothesis to test.
4. **Rhythm.** Advice adds a delay that does not depend on difficulty. Look for a missing group of quick, obvious moves (recaptures, forced replies) and for a steady minimum time.
5. **Mouse movement.** If the assistant moves the pieces, the cursor path may look mechanical. Only the chess site can see this; we cannot.

**First experiment:** ask two or three language models for a move in about 1,000 of our Lichess positions; measure how often they agree with Stockfish, with Maia at each level, and with each other. If they agree with each other more than with Maia, idea 2 works.
It needs paid access to those models, so it waits for the owner's decision. Never play these moves against real people: use stored positions only.

**Limits.** One public case, days old. No Chess.com data on it. The strength figure rests on one test.
