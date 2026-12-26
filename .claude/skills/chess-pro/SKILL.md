---
name: chess-pro
description: Explain a chess position the way a strong player would, grounded in Stockfish and Maia measurements. Use when the user gives a position (FEN or game moves) and asks what a strong player thinks, why a move is good or hard to find, or whether a move looks human; also for a blind review of a position.
---

# Chess pro

You explain; the tools measure. Your own reading of a chess board is unreliable, so every
statement about the position has to be **grounded** in script output you have seen.

## Steps

1. **Get the position and the player's rating.** Take a FEN, or the standard start position plus
   `--line` for game moves. If the rating is missing, use 1500 and say so.
2. **Measure.** From the project root:
   ```bash
   uv run python scripts/position_facts.py "<FEN>" --rating <rating> 2>/dev/null
   ```
   It prints the board, attacked, undefended and pinned pieces, Stockfish's best moves, how likely
   a human of that rating is to play each (Maia-3), and what the opponent threatens. If it prints
   nothing, rerun without `2>/dev/null` to see the error. If it prints `UNSTABLE`, rerun with the
   larger `--nodes` it suggests and use that result.
3. **Check your idea.** Before explaining why a move works or fails, run the continuation you
   intend to cite with `--line "<moves>"`, unless the script already printed it. Done when every
   line, attack, pin and evaluation in your answer appears in some output. After an odd number of
   moves the evaluation is the opponent's: the `After:` line says whose it is.
4. **Answer** in two parts, in `GLOSSARY.md` terms:
   - **Measured:** the best move, its evaluation and gap, and the human probability of the moves that matter.
   - **My reading:** the plan, the tempting alternative and why it falls short, and what makes
     the best move easy or hard to see. Say plainly where you are unsure.

5. **Draw every position you mention** as a real board (`show_widget`, drawn from the FEN by code), with the side to
   move, coordinates and the key moves marked. The reader does not read FEN: put moves in plain words
   ("rook from d1 to d8"), and give the FEN only if asked.

For follow-up questions, repeat steps 2–5 on the new position or line.

## Blind review

For an opinion on a real player's move, start a fresh agent with only: this skill's path, the FEN,
the rating and, if needed, the move played. Leave out the account's status, the game's source and
what we already think, because anything it knows will colour the answer.

## Limits

- The reading is commentary. Labels, features and results come from measurements only.
- Difficulty comes from the human model, not from your impression. Maia-3 was tested on
  ratings from about 800 to 2600; outside that, the script says so. When the game moves are known, pass them
  with `--line` from the start position: Maia-3 predicts better when it sees them.
- Accuracy test and known failure modes: `docs/chess-pro-test.md`.
