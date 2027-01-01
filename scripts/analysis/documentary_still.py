"""The camera's autofocus makes the picture bigger and smaller ("focus breathing"). How much, and how to undo it?

    data/film/gray VIDEO FROM TO data/film/camera/v14/gray.raw          # documentary_gray.swift, one for each piece
    uv run python scripts/analysis/documentary_still.py 14 15 16        # writes data/film/camera/v14/still.txt ..., read by documentary_camera.swift ("room" version)
    uv run python scripts/analysis/documentary_still.py check 14 1.204 -8 107       # the finished video: gray_done.raw, then zoom, right and down from documentary_pieces.sh

Wall, door and wardrobe do not move. So every picture is laid on the middle one of the piece: size, sideways and up-down are changed until the room fits (least squares on the
brightness edges; light and contrast may differ). The person and the chair are left out. A line of still.txt: size, pixels to the right, pixels down (1920 x 1080, around the middle).
Smoothed over about 2 pictures, so that measuring noise does not become a tremble. Blur while the lens searches stays: only the movement goes.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates

W, H = 960, 540


def room(zoom=1.0, right=0.0, down=0.0):                       # where only the room is, in the camera's picture (or in the finished one: its zoom and place, documentary_pieces.sh)
    y, x = np.mgrid[0:H, 0:W]
    x, y = (x - W / 2) / zoom + W / 2 - right / 2, H - (H - y + down / 2) / zoom
    person = ((x > 300) & (x < 650) & (y > 40)) | ((x > 170) & (x < 790) & (y > 330))
    edge = (x < 25) | (x > W - 25) | (y < 20) | (y > H - 20)
    return ~person & ~edge


def fit(ref, gx, gy, use, pic, start):
    y, x = np.nonzero(use)
    u, v = x - W / 2, y - H / 2
    p = np.array(start, float)                                 # size - 1, right, down
    gxu, gyv, r = gx[use], gy[use], ref[use]
    a = np.c_[gxu * u + gyv * v, gxu, gyv, r, np.ones_like(r)]
    for _ in range(12):
        now = map_coordinates(pic, [H / 2 + v * (1 + p[0]) + p[2], W / 2 + u * (1 + p[0]) + p[1]], order=1, mode="nearest")
        d = now - r
        w = 1 / (1 + (d / 6) ** 2)                             # points that do not fit (a hand, a shadow) count little
        step = np.linalg.solve(a.T @ (a * w[:, None]), a.T @ (d * w))
        p -= step[:3]
        if np.abs(step[:3] * [400, 1, 1]).max() < 0.002:
            break
    return p


if __name__ == "__main__":
    check = sys.argv[1] == "check"                             # check 14 1.204 -8 107: the finished video, measured the same way; nothing is written
    use = room(*map(float, sys.argv[3:6])) if check else room()
    for k in sys.argv[2:3] if check else sys.argv[1:]:
        d = Path(f"data/film/camera/v{k}")
        pics = np.fromfile(d / ("gray_done.raw" if check else "gray.raw"), np.uint8).reshape(-1, H, W)
        soft = [gaussian_filter(p.astype(np.float32), 1.5) for p in pics]
        mid = len(soft) // 2
        ref = soft[mid]
        gy, gx = np.gradient(ref)
        where = use & (np.hypot(gx, gy) > 0.8)
        got = np.zeros((len(soft), 3))
        for way in (range(mid + 1, len(soft)), range(mid - 1, -1, -1)):
            p = np.zeros(3)
            for i in way:
                p = got[i] = fit(ref, gx, gy, where, soft[i], p)
        s = gaussian_filter1d(got, 1.0, axis=0)
        if not check:
            np.savetxt(d / "still.txt", np.c_[1 + s[:, 0], 2 * s[:, 1:]], fmt="%.6f")
        big = 100 * got[:, 0]
        print(f"v{k}: {len(soft)} pictures, {where.sum()} points; size from {big.min():+.2f} to {big.max():+.2f}% (middle half {np.percentile(big, 25):+.2f} to {np.percentile(big, 75):+.2f}), "
              f"sideways {np.ptp(2 * got[:, 1]):.1f}, up-down {np.ptp(2 * got[:, 2]):.1f} pixels, noise about {100 * np.std(got[:, 0] - s[:, 0]):.3f}%")
        print("   size in %, 5 a second:", " ".join(f"{b:+.1f}" for b in big[::6]))
