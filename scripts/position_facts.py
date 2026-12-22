"""Measured facts about one position: Stockfish, Maia-1 and the board itself.

    uv run python scripts/position_facts.py "<FEN>" --rating 1500
    uv run python scripts/position_facts.py "<FEN>" --rating 1500 --line "Nf3 Nc6 Bb5"

--line plays moves (SAN or UCI) first, then reports on the position reached.
All evaluations are from the point of view of the side to move in the position shown.
"""

import argparse
import math
import sys

import chess
import chess.engine

from fishy.features.engine import MATE_CP, open_stockfish
from fishy.features.human import move_probabilities, nearest_maia, open_maia


def win_probability(cp: int) -> float:
    """Lichess's centipawn -> win probability curve (0-100)."""
    return 100 / (1 + math.exp(-0.00368208 * cp))


def wp(score: chess.engine.Score) -> float:
    return win_probability(score.score(mate_score=MATE_CP))


def show_eval(score: chess.engine.Score) -> str:
    cp = score.score(mate_score=100_000)
    if score.is_mate():
        return f"mate {score.mate():+d}"
    return f"{cp:+d} cp, WP {win_probability(cp):.0f}%"


def play_line(board: chess.Board, line: str) -> None:
    for token in line.split():
        if token.rstrip(".").isdigit():
            continue
        try:
            board.push_san(token)
        except ValueError:
            try:
                board.push_uci(token)
            except ValueError:
                sys.exit(f"ILLEGAL: {token!r} cannot be played in {board.fen()}")


def squares(board: chess.Board, found) -> str:
    return ", ".join(f"{board.piece_at(s).symbol()}{chess.square_name(s)}" for s in found) or "none"


def board_facts(board: chess.Board) -> list[str]:
    out = []
    for color, name in ((chess.WHITE, "White"), (chess.BLACK, "Black")):
        own = [s for s in chess.SquareSet(board.occupied_co[color]) if board.piece_type_at(s) != chess.KING]
        attacked = [s for s in own if board.is_attacked_by(not color, s)]
        out.append(f"{name} pieces: {squares(board, chess.SquareSet(board.occupied_co[color]))}")
        loose = [s for s in own if not board.is_attacked_by(color, s)]
        out.append(f"  undefended: {squares(board, loose)}")
        out.append(f"  undefended AND attacked: {squares(board, [s for s in loose if s in attacked])}")
        out.append(f"  pinned to the king: {squares(board, [s for s in own if board.is_pinned(color, s)])}")
        for s in attacked:
            by, dfd = board.attackers(not color, s), board.attackers(color, s)
            out.append(f"  {squares(board, [s])} attacked by {squares(board, by)}; defended by {squares(board, dfd)}")
    return out


def extended(sf: chess.engine.SimpleEngine, board: chess.Board, pv: list[chess.Move], want: int, nodes: int) -> str:
    """The line in SAN; short engine lines are continued with a further search."""
    pv, end = list(pv[:want]), board.copy()
    for mv in pv:
        end.push(mv)
    while len(pv) < want and not end.is_game_over():
        more = sf.analyse(end, chess.engine.Limit(nodes=nodes))["pv"][: want - len(pv)]
        for mv in more:
            end.push(mv)
        pv += more
    return board.variation_san(pv)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fen")
    ap.add_argument("--rating", type=int, required=True, help="player rating, for the human model")
    ap.add_argument("--line", default="", help="moves to play before analysing")
    ap.add_argument("--nodes", type=int, default=2_000_000)
    ap.add_argument("--top", type=int, default=5, help="moves to list per engine/model")
    args = ap.parse_args()

    try:
        board = chess.Board(args.fen)
    except ValueError as e:
        sys.exit(f"INVALID FEN: {e}")
    if not board.is_valid():
        sys.exit(f"INVALID POSITION: {board.status()!r}")
    play_line(board, args.line)

    print(board, "\n")
    print(f"FEN: {board.fen()}")
    if args.line:
        same = board.turn == chess.Board(args.fen).turn
        print(f"After: {args.line}. Evaluations below are for {'White' if board.turn else 'Black'}, "
              f"{'the same side as' if same else 'the OPPONENT of the side to move'} in the starting FEN.")
    print(f"To move: {'White' if board.turn else 'Black'}{' (in check)' if board.is_check() else ''}; "
          f"{board.legal_moves.count()} legal moves\n")
    print("\n".join(board_facts(board)))
    if board.is_game_over():
        print(f"\nGame over: {board.result()} ({board.outcome().termination.name})")
        return

    with open_maia(args.rating) as maia:
        human = move_probabilities(maia, board)
    net = nearest_maia(args.rating)
    limit, short = chess.engine.Limit(nodes=args.nodes), chess.engine.Limit(nodes=args.nodes // 5)
    with open_stockfish(threads=4, hash_mb=256) as sf:
        # The single-line search is the most reliable number; the multi-line one splits its effort.
        main_info = sf.analyse(board, limit)
        best, best_score = main_info["pv"][0], main_info["score"].relative
        rows = {i["pv"][0]: (i["score"].relative, i["pv"]) for i in sf.analyse(board, limit, multipv=args.top)}
        multi_best = next(iter(rows))
        multi_wp = wp(rows[multi_best][0])
        rows[best] = (best_score, main_info["pv"])
        for mv in list(human)[: args.top]:  # also evaluate what humans play, even when it is bad
            if mv not in rows:
                i = sf.analyse(board, short, root_moves=[mv])
                rows[mv] = (i["score"].relative, i["pv"])

        print(f"\nBest move: {board.san(best)}  {show_eval(best_score)}  ({args.nodes:,} nodes)")
        print(f"  line: {extended(sf, board, main_info['pv'], 8, args.nodes // 10)}")
        if multi_best != best or abs(multi_wp - wp(best_score)) > 5:
            print(f"  UNSTABLE: a second search prefers {board.san(multi_best)} at WP {multi_wp:.0f}%. "
                  "Rerun with --nodes 20000000 before relying on this.")

        print(f"\nEngine's and humans' main moves, best first (human = Maia-{net} probability):")
        for mv, (score, pv) in sorted(rows.items(), key=lambda kv: -kv[1][0].score(mate_score=MATE_CP * 100)):
            drop = max(0.0, wp(best_score) - wp(score))
            print(f"  {board.san(mv):<7} human {human[mv]:5.1%}   {show_eval(score):<22} costs {drop:2.0f} WP points   "
                  f"line: {extended(sf, board, pv, 6, args.nodes // 50)}")

        if not board.is_check():
            passed = board.copy()
            passed.push(chess.Move.null())
            i = sf.analyse(passed, short)
            print(f"\nIf {'White' if board.turn else 'Black'} passed, the opponent's best would be "
                  f"{extended(sf, passed, i['pv'], 5, args.nodes // 50)}  ({show_eval(i['score'].relative)} for the opponent)")

    if args.rating not in range(1050, 1951):
        print(f"\nNOTE: rating {args.rating} is outside Maia-1's 1100-1900 range; Maia-{net} was used instead.")


if __name__ == "__main__":
    main()
