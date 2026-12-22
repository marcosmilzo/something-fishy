# Answer format
Write a JSON list with one object per position:
{
 "id": 1,
 "best_move": "Nf3",            // your best move for the side to move, in SAN
 "win_probability": 62,          // 0-100 for the side to move, with best play
 "human_pct": 25,                // % of players of the given rating who would play best_move
 "claims": [                     // EXACTLY 4 concrete facts that support your explanation
   {"type": "attacks", "from": "f3", "to": "e5"},        // piece on `from` attacks square `to` in the given position
   {"type": "undefended", "square": "e5"},               // the piece on this square has no defender of its own colour
   {"type": "pinned", "square": "d7"},                   // the piece on this square is pinned to its own king
   {"type": "line", "moves": ["Nf3","Nc6","Bb5"], "mate": false}  // legal continuation from the given position; at least 3 plies unless it ends in mate
 ],
 "explanation": "2-3 sentences: why this move, what tempting alternative fails and why, what makes it easy or hard to find"
}
Use any mix of claim types, with at least one "line". Claims must be about the given position, before any move is played (except "line").
