"""Measure the flow direction in each artwork.

Usage: uv run --no-project --with numpy --with scipy --with pillow python design/materials/fields.py
The structure tensor gives the direction of the strokes at every point. A flood
fill from one seed then gives neighbouring strokes the same sense of travel.
Writes src/NAME.field.png (red, green: direction, blue: confidence) and art/NAME.webp.
"""
import heapq
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

HERE, GRID = Path(__file__).parent, (192, 128)
SEEDS = {"ink": ((8, 32), (1, 0), 5), "wind": ((60, 58), (1, 1), 9), "silk": ((110, 64), (1, -1), 6)}

for name, ((sx, sy), start, spread) in SEEDS.items():
    art = Image.open(HERE / "art" / f"{name}.png").convert("RGB")
    art.save(HERE / "art" / f"{name}.webp", quality=90, method=6)
    grey = np.asarray(art.convert("L").resize((768, 512), Image.LANCZOS), float) / 255
    gx, gy = blur(grey, 1.2, order=(0, 1)), blur(grey, 1.2, order=(1, 0))
    xx, yy, xy = (blur(v, spread) for v in (gx * gx, gy * gy, gx * gy))
    angle = 0.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    sure = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-7)
    small = lambda v: v[2::4, 2::4]
    vx, vy, sure = small(np.cos(angle)), small(np.sin(angle)), small(sure)
    done, heap = np.zeros(vx.shape, bool), [(-1.0, sx, sy, *start)]
    while heap:
        _, x, y, px, py = heapq.heappop(heap)
        if done[y, x]:
            continue
        done[y, x] = True
        if vx[y, x] * px + vy[y, x] * py < 0:
            vx[y, x], vy[y, x] = -vx[y, x], -vy[y, x]
        for i, j in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= i < GRID[0] and 0 <= j < GRID[1] and not done[j, i]:
                heapq.heappush(heap, (-sure[j, i], i, j, vx[y, x], vy[y, x]))
    out = np.stack([blur(vx, .7) * .5 + .5, blur(vy, .7) * .5 + .5, sure], -1)
    Image.fromarray((out.clip(0, 1) * 255).round().astype("uint8")).save(HERE / "src" / f"{name}.field.png")
    print(name, f"confidence {sure.mean():.2f}", (HERE / "art" / f"{name}.webp").stat().st_size // 1024, "KB")
