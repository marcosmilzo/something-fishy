"""Stream games out of a Lichess open-database monthly dump (.pgn.zst).

The dumps (https://database.lichess.org/) are tens of GB compressed, so we never
download a whole file: we stream-decompress from a URL or local path and stop once
we have collected enough games that pass the filters.
"""

from __future__ import annotations

import io
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

import chess.pgn
import httpx
import zstandard

DUMP_URL = "https://database.lichess.org/standard/lichess_db_standard_rated_{month}.pgn.zst"


@dataclass
class GameFilter:
    """Which games to keep. Defaults: rated blitz and rapid, with clock times."""

    events: tuple[str, ...] = ("Rated Blitz game", "Rated Rapid game")
    min_elo: int = 0
    max_elo: int = 4000
    min_plies: int = 20
    require_clock: bool = True
    exclude_terminations: tuple[str, ...] = ("Abandoned", "Rules infraction")

    def header_ok(self, headers: Mapping[str, str]) -> bool:
        if headers.get("Event") not in self.events:
            return False
        if headers.get("Termination") in self.exclude_terminations:
            return False
        try:
            white, black = int(headers["WhiteElo"]), int(headers["BlackElo"])
        except (KeyError, ValueError):
            return False
        return all(self.min_elo <= e <= self.max_elo for e in (white, black))

    def game_ok(self, game: chess.pgn.Game) -> bool:
        moves = list(game.mainline())
        if len(moves) < self.min_plies:
            return False
        if self.require_clock and moves[0].clock() is None:
            return False
        return True


def _text_stream(source: str | Path) -> Iterator[io.TextIOBase]:
    dctx = zstandard.ZstdDecompressor(max_window_size=2**31)
    if str(source).startswith(("http://", "https://")):
        with httpx.stream("GET", str(source), timeout=60, follow_redirects=True) as resp:
            resp.raise_for_status()
            raw = _IterStream(resp.iter_raw())
            yield io.TextIOWrapper(dctx.stream_reader(raw, read_across_frames=True), encoding="utf-8")
    else:
        with open(source, "rb") as fh:
            yield io.TextIOWrapper(dctx.stream_reader(fh, read_across_frames=True), encoding="utf-8")


class _IterStream(io.RawIOBase):
    """Adapt an iterator of bytes chunks into a readable file object."""

    def __init__(self, chunks: Iterator[bytes]):
        self._chunks = chunks
        self._buf = b""

    def readable(self) -> bool:
        return True

    def readinto(self, b) -> int:
        while not self._buf:
            try:
                self._buf = next(self._chunks)
            except StopIteration:
                return 0
        n = min(len(b), len(self._buf))
        b[:n] = self._buf[:n]
        self._buf = self._buf[n:]
        return n


_HEADER_RE = re.compile(r'^\[(\w+) "(.*)"\]\s*$')


def _iter_raw_games(text: io.TextIOBase) -> Iterator[tuple[dict[str, str], str]]:
    """Split a PGN stream into (headers, full game text) without parsing moves."""
    headers: dict[str, str] = {}
    lines: list[str] = []
    in_moves = False
    for line in text:
        if line.startswith("["):
            if in_moves:  # a new game starts
                yield headers, "".join(lines)
                headers, lines, in_moves = {}, [], False
            m = _HEADER_RE.match(line)
            if m:
                headers[m.group(1)] = m.group(2)
        elif line.strip():
            in_moves = True
        lines.append(line)
    if headers:
        yield headers, "".join(lines)


def iter_games(source: str | Path, flt: GameFilter | None = None) -> Iterator[chess.pgn.Game]:
    """Yield games from a .pgn.zst file or URL that pass ``flt``.

    Headers are checked before parsing moves, so skipped games are cheap.
    """
    flt = flt or GameFilter()
    for text in _text_stream(source):
        for headers, raw in _iter_raw_games(text):
            if not flt.header_ok(headers):
                continue
            game = chess.pgn.read_game(io.StringIO(raw))
            if game is not None and flt.game_ok(game):
                yield game


def month_url(month: str) -> str:
    """URL of a monthly dump, ``month`` like ``"2024-01"``."""
    return DUMP_URL.format(month=month)
