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
import OpenEXR

STEP = 3200  # movement is stored in steps of 1/3200 of the picture width


def vectors(path):
    file = OpenEXR.File(str(path), separate_channels=True)
    layer = next(p for p in file.parts if p.name().endswith("Vector")).channels
    v = {name[-1]: ch.pixels for name, ch in layer.items()}
    w = v["X"].shape[1]
    return [np.rint(c / w * STEP).clip(-32000, 32000).astype(np.int16) for c in (-v["Z"], v["W"], v["X"], -v["Y"])]


maps = [vectors(p) for p in sorted(Path(sys.argv[1]).glob("*.exr"))]
h, w = maps[0][0].shape
planes = np.stack([np.stack([*a[:2], *b[2:]]) for a, b in zip(maps, maps[1:])])
# Neighbouring points move alike, so store the differences: they squeeze far better.
diff = np.diff(planes, axis=-1, prepend=np.int16(0)).astype("<i2")
raw = np.frombuffer(diff.tobytes(), np.uint8).reshape(-1, 2)
head = struct.pack("<4H", w, h, len(planes), STEP)
Path(sys.argv[2]).write_bytes(gzip.compress(head + raw[:, 0].tobytes() + raw[:, 1].tobytes(), 9, mtime=0))
