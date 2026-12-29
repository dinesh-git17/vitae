"""Packs the movement maps from scene.py --flow into one small file for the page.

    uv run --no-project --with OpenEXR --with numpy python motion.py EXR_DIR OUT_FILE

For each neighbouring pair of pictures it stores where every point goes next, and where the
next picture's points came from. The page uses both to draw the views in between.
"""
import gzip
import struct
import sys
from pathlib import Path

import numpy as np

STEP = 1600  # movement is stored in steps of 1/1600 of the picture width, half a dot on a phone


def pack(planes, step=STEP):
    """Squeezes the maps, shaped pairs, 4, height, width, whole steps.

    Neighbouring points move alike, so each is guessed from the ones to its left and above, and
    only the miss is stored. Small misses either way become small numbers, which squeeze best.
    """
    pairs, _, h, w = planes.shape
    x = planes.astype(np.int32)
    edged = np.pad(x, ((0, 0), (0, 0), (1, 0), (1, 0)))
    left, up, corner = edged[..., 1:, :-1], edged[..., :-1, 1:], edged[..., :-1, :-1]
    low, high = np.minimum(left, up), np.maximum(left, up)
    miss = x - np.where(corner >= high, low, np.where(corner <= low, high, left + up - corner))
    raw = np.frombuffer(((miss << 1) ^ (miss >> 31)).astype("<u2").tobytes(), np.uint8).reshape(-1, 2)
    head = struct.pack("<4H", w, h, pairs, step)
    return gzip.compress(head + raw[:, 0].tobytes() + raw[:, 1].tobytes(), 9, mtime=0)


def vectors(path):
    import OpenEXR

    file = OpenEXR.File(str(path), separate_channels=True)
    layer = next(p for p in file.parts if p.name().endswith("Vector")).channels
    v = {name[-1]: ch.pixels for name, ch in layer.items()}
    w = v["X"].shape[1]
    return [np.rint(c / w * STEP).clip(-32000, 32000).astype(np.int16) for c in (-v["Z"], v["W"], v["X"], -v["Y"])]


if __name__ == "__main__":
    maps = [vectors(p) for p in sorted(Path(sys.argv[1]).glob("*.exr"))]
    Path(sys.argv[2]).write_bytes(pack(np.stack([np.stack([*a[:2], *b[2:]]) for a, b in zip(maps, maps[1:])])))
