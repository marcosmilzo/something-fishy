
import zstandard

from fishy.ingest.lichess_dump import GameFilter, _text_stream, iter_games

BLITZ = '''[Event "Rated Blitz game"]
[Site "https://lichess.org/abc12345"]
[White "a"]
[Black "b"]
[Result "1-0"]
[WhiteElo "1500"]
[BlackElo "1510"]
[TimeControl "180+0"]
[Termination "Normal"]

1. e4 { [%clk 0:03:00] } 1... e5 { [%clk 0:03:00] } 2. Nf3 { [%clk 0:02:58] } 2... Nc6 { [%clk 0:02:57] } 1-0

'''
BULLET = BLITZ.replace("Rated Blitz game", "Rated Bullet game").replace("abc12345", "zzz99999")


def _zst(tmp_path, text):
    p = tmp_path / "t.pgn.zst"
    p.write_bytes(zstandard.ZstdCompressor().compress(text.encode()))
    return p


def test_filters_by_event_and_keeps_moves(tmp_path):
    src = _zst(tmp_path, BULLET + BLITZ)
    games = list(iter_games(src, GameFilter(min_plies=4)))
    assert [g.headers["Site"] for g in games] == ["https://lichess.org/abc12345"]
    assert len(list(games[0].mainline())) == 4
    assert games[0].next().clock() == 180


def test_min_plies(tmp_path):
    src = _zst(tmp_path, BLITZ)
    assert list(iter_games(src, GameFilter(min_plies=20))) == []


def test_text_stream_reads_all_zstd_frames(tmp_path):
    # Lichess files can be several zstd frames back to back; stopping after the first loses data silently.
    path = tmp_path / "multi.zst"
    path.write_bytes(zstandard.compress(b"first\n") + zstandard.compress(b"second\n"))
    assert [line for text in _text_stream(path) for line in text] == ["first\n", "second\n"]
