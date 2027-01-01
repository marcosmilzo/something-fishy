"""What could the video's small picture on YouTube look like? Draws three, in the film's colours, with its fish and its own position.

    uv run python scripts/analysis/documentary_thumbnail.py          # documentary/thumbnail/*.png, 1280 x 720 (local only)

Few words, which do not repeat the title. The lower right corner stays empty: YouTube writes the length of the video there.
The position is the real game of chapter 2 (ChessFraud, CC BY 4.0; data/analysis/documentary_data.json, "rare"); the pieces are Cburnett's, from python-chess.
"""
import json
import math
import random
import subprocess
from pathlib import Path

import chess
import chess.svg

OUT = Path("documentary/thumbnail")
INK, CORAL, FISH, WHITE = "#08222b", "#ff7a59", "#a9d8cf", "#eef7f4"
DARK = {CORAL: "#c9502f", FISH: "#6fa79f"}


def fish(x, y, size, color, turn=0, flip=False):
    return f'''<g transform="translate({x:.1f} {y:.1f}) rotate({turn:.1f}) scale({-size if flip else size:.3f} {size:.3f})"><path fill="{DARK[color]}" d="M13-8Q2-34-20-30Q-13-12-17-8ZM9 8Q2 25-13 26Q-7 12-8 8Z"/>
<g fill="{color}"><circle cx="34" cy="0" r="16.5"/><ellipse cx="17" cy="0" rx="4.5" ry="17"/><path d="M17-10Q-12-7-36-20L-36 20Q-12 7 17 10Z"/><path d="M-37-24Q-44 0-37 24L-47 27Q-54 0-47-27Z"/></g>
<ellipse cx="40" cy="-4.5" rx="3.6" ry="2.6" fill="{INK}"/></g>'''


def text(s, x, y, size, color=WHITE, anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="Avenir Next" font-weight="900" font-size="{size}" fill="{color}" text-anchor="{anchor}">{s}</text>'


def page(body):
    rays = "".join(f'<path d="M{x} 0L{x + 90} 0L{x - 150} 720L{x - 330} 720Z" fill="#ffffff" fill-opacity="0.045"/>' for x in (260, 560, 840, 1160, 1460))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1280 720" width="1280" height="720">
<defs><linearGradient id="w" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b6b7d"/><stop offset="0.55" stop-color="#0d3f4e"/><stop offset="1" stop-color="#04161c"/></linearGradient></defs>
<rect width="1280" height="720" fill="url(#w)"/>{rays}{body}</svg>'''


def shoal():                                                                   # many look one way, one the other
    random.seed(4)
    out = []
    for row in range(4):
        for col in range(7):
            x, y = 130 + col * 175 + (row % 2) * 80, 330 + row * 105
            if (row, col) in ((1, 3), (1, 4), (2, 4), (2, 3)) or (x > 1010 and y > 590) or x > 1230:
                continue
            out.append(fish(x + random.uniform(-10, 10), y + random.uniform(-10, 10), 1.25, FISH, random.uniform(-6, 6)))
    return page("".join(out) + fish(792, 490, 3.0, CORAL, 4, flip=True) + text("One of them", 70, 130, 116) + text("had help.", 70, 250, 116, CORAL))


def board():
    d = json.loads(Path("data/analysis/documentary_data.json").read_text())["rare"][0]
    b, move = chess.Board(d["fen"]), chess.Move.from_uci(d["played"])
    s, x0, y0 = 80, 40, 40
    out = []
    at = lambda q: (x0 + chess.square_file(q) * s, y0 + (7 - chess.square_rank(q)) * s)
    for q in chess.SQUARES:
        x, y = at(q)
        light = (chess.square_file(q) + chess.square_rank(q)) % 2
        out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{"#8fb5b0" if light else "#3b6f79"}"/>')
    for q, p in b.piece_map().items():
        x, y = at(q)
        out.append(f'<g transform="translate({x} {y}) scale({s / 45})">{chess.svg.PIECES[p.symbol()]}</g>')
    (ax, ay), (bx, by) = at(move.from_square), at(move.to_square)
    ax, ay, bx, by = ax + s / 2, ay + s / 2, bx + s / 2, by + s / 2
    a = math.atan2(by - ay, bx - ax)
    ex, ey = bx - 34 * math.cos(a), by - 34 * math.sin(a)
    head = " ".join(f"{bx + r * math.cos(a + w):.1f},{by + r * math.sin(a + w):.1f}" for r, w in ((8, 0), (48, 2.55), (48, -2.55)))
    out.append(f'<path d="M{ax + 30 * math.cos(a):.1f} {ay + 30 * math.sin(a):.1f}L{ex:.1f} {ey:.1f}" stroke="{CORAL}" stroke-width="17" stroke-linecap="round"/><polygon points="{head}" fill="{CORAL}"/>')
    return page("".join(out) + text("Would", 728, 160, 108) + text("you play", 728, 275, 108) + text("this?", 728, 390, 108, CORAL) + fish(850, 560, 2.1, CORAL, -4))


def big():
    return page(fish(600, 470, 7.6, CORAL, -5) + text("Too good?", 640, 165, 170, WHITE, "middle"))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in (("1_one_had_help", shoal()), ("2_would_you", board()), ("3_too_good", big())):
        f = OUT / f"{name}.svg"
        f.write_text(svg)
        subprocess.run(["sips", "-s", "format", "png", str(f), "--out", str(f.with_suffix(".png"))], check=True, capture_output=True)
        f.unlink()
        print(f.with_suffix(".png"), f"{f.with_suffix('.png').stat().st_size / 1000:.0f} kB")
