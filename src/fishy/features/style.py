"""What kind of move is it? Habits that may show a player's taste. Meaning of each: docs/playing-style.md."""

from __future__ import annotations

import chess
import numpy as np

HABITS = [
    "trades", "queen trades", "other captures", "pawn moves", "pawns at the king", "knight moves", "bishop moves", "rook moves", "queen moves",
    "king moves", "checks", "aims at the king", "retreats", "enters their half", "offers material", "moves an attacked piece", "long moves",
]
VALUE = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 99}


def reach(kind: int, square: int, busy: int) -> int:
    """Squares a piece (not a pawn) attacks from a square, given which squares are taken."""
    if kind == chess.KNIGHT:
        return chess.BB_KNIGHT_ATTACKS[square]
    if kind == chess.KING:
        return chess.BB_KING_ATTACKS[square]
    out = 0
    if kind in (chess.BISHOP, chess.QUEEN):
        out |= chess.BB_DIAG_ATTACKS[square][chess.BB_DIAG_MASKS[square] & busy]
    if kind in (chess.ROOK, chess.QUEEN):
        out |= chess.BB_RANK_ATTACKS[square][chess.BB_RANK_MASKS[square] & busy] | chess.BB_FILE_ATTACKS[square][chess.BB_FILE_MASKS[square] & busy]
    return out


def habits(b: chess.Board, moves: list[chess.Move]) -> np.ndarray:
    """One row per move, one column per habit (1 or 0)."""
    me, king = b.turn, b.king(not b.turn)
    zone, busy, out = chess.BB_KING_ATTACKS[king] | chess.BB_SQUARES[king], b.occupied, np.zeros((len(moves), len(HABITS)), np.float32)
    lowest: dict[int, int] = {}  # cheapest enemy piece attacking a square; 0 = none

    def cheapest(square: int) -> int:
        if square not in lowest:
            lowest[square] = min((VALUE[b.piece_type_at(a)] for a in b.attackers(not me, square)), default=0)
        return lowest[square]

    for i, m in enumerate(moves):
        a, z = m.from_square, m.to_square
        man, taken = b.piece_type_at(a), b.piece_type_at(z) or (chess.PAWN if b.is_en_passant(m) else None)
        pawn, threat = man == chess.PAWN, cheapest(z)
        trade = taken is not None and taken != chess.PAWN and abs(VALUE[taken] - VALUE[man]) <= 1 and threat > 0
        up = (chess.square_rank(z) - chess.square_rank(a)) * (1 if me else -1)
        rank = chess.square_rank(z) if me else 7 - chess.square_rank(z)
        near = pawn and taken is None and abs(chess.square_file(z) - chess.square_file(king)) <= 1
        aims = not pawn and (reach(man, z, busy & ~chess.BB_SQUARES[a]) & zone).bit_count() > (reach(man, a, busy) & zone).bit_count()
        worth = VALUE[taken] if taken else 0
        gives = man != chess.KING and threat > 0 and not trade and (threat < VALUE[man] - 1 or len(b.attackers(me, z)) <= (0 if pawn and taken is None else 1)) and VALUE[man] > worth
        out[i] = [
            trade, trade and man == chess.QUEEN, taken is not None and not trade, pawn and taken is None and not near, near, man == chess.KNIGHT, man == chess.BISHOP,
            man == chess.ROOK, man == chess.QUEEN, man == chess.KING, b.gives_check(m), aims, not pawn and up < 0, not pawn and rank >= 4, gives,
            man != chess.KING and 0 < cheapest(a) and (cheapest(a) < VALUE[man] or not b.is_attacked_by(me, a)), not pawn and chess.square_distance(a, z) >= 4,
        ]
    return out
