"""Draws the flat pictures in the room: monitor, notebook, otter print, skyline print."""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "textures"
OUT.mkdir(exist_ok=True)
random.seed(4)


def hand(size):
    for path in (
        "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf",
        "/System/Library/Fonts/Noteworthy.ttc",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def monitor():
    w, h = 1680, 720
    im = Image.new("RGB", (w, h), "#151b26")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 34), fill="#1d2532")
    d.rectangle((0, 34, 250, h), fill="#1a212d")
    for i in range(17):
        x = 30 + 22 * random.choice([0, 1, 1, 2])
        d.rounded_rectangle((x, 66 + i * 36, x + random.randint(70, 130), 76 + i * 36), 5, fill="#53627a")
    colours = ["#e0a05a", "#7fb2d9", "#c9d1dc", "#8fbf8a", "#d9806b", "#8c97a8"]
    indent = 0
    for i in range(24):
        indent = max(0, min(4, indent + random.choice([-1, 0, 0, 1])))
        x = 300 + indent * 34
        for _ in range(random.randint(1, 5)):
            run = random.randint(30, 130)
            if x + run > 980:
                break
            d.rounded_rectangle((x, 64 + i * 27, x + run, 75 + i * 27), 5, fill=random.choice(colours))
            x += run + 14
    # Runs of one task, repeated. Filled squares passed, hollow ones did not.
    d.rounded_rectangle((1030, 62, 1650, 400), 14, fill="#1b2330")
    for r in range(5):
        for c in range(10):
            x, y = 1066 + c * 57, 92 + r * 58
            if random.random() < 0.8:
                d.rounded_rectangle((x, y, x + 38, y + 38), 8, fill="#e8b06a")
            else:
                d.rounded_rectangle((x, y, x + 38, y + 38), 8, outline="#6d7c93", width=4)
    d.rounded_rectangle((1030, 424, 1650, 690), 14, fill="#1b2330")
    pts = [(1060 + i * 28, 640 - 7 * i - 26 * math.sin(i * 0.9) - random.randint(0, 24)) for i in range(21)]
    d.polygon(pts + [(pts[-1][0], 660), (1060, 660)], fill="#2b3e58")
    d.line(pts, fill="#8fc0e8", width=6, joint="curve")
    im.save(OUT / "monitor.png")


def notebook():
    w, h = 640, 860
    im = Image.new("RGB", (w, h), "#efe3c8")
    d = ImageDraw.Draw(im)
    f = hand(50)
    lines = ["P(A|B) = P(B|A) P(A)", "                    P(B)", "E[X] = ∫ x p(x) dx", "Var(X) = E[X²] - E[X]²", "dy/dt = f(t, y)"]
    ys = [70, 138, 250, 350, 450]
    for text, y in zip(lines, ys):
        d.text((70, y), text, font=f, fill="#3a3734")
    d.line((285, 134, 560, 134), fill="#3a3734", width=4)
    curve = [(90 + i, 780 - 190 * math.exp(-(((i - 230) / 85) ** 2))) for i in range(0, 461, 6)]
    d.line(curve, fill="#3a3734", width=5, joint="curve")
    d.line((80, 784, 570, 784), fill="#3a3734", width=4)
    im.save(OUT / "notebook.png")


def otters():
    s = 3
    w, h = 520 * s, 620 * s
    im = Image.new("RGB", (w, h), "#d9cfd2")
    d = ImageDraw.Draw(im)

    def e(cx, cy, rx, ry, c):
        d.ellipse(((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s), fill=c)

    d.rectangle((0, 470 * s, w, h), fill="#aab6c2")
    for cx, lean, fur, scarf in ((180, 12, "#7a5136", "#a9525a"), (340, -12, "#68452f", "#4f6b62")):
        e(cx, 520, 98, 170, fur)
        hx = cx + lean
        e(hx - 86, 256, 13, 14, fur)
        e(hx + 86, 256, 13, 14, fur)
        e(hx, 282, 94, 72, fur)
        e(hx, 312, 64, 40, "#d6b792")
        e(hx, 292, 17, 11, "#2c211c")
        for ex in (-46, 46):
            e(hx + ex, 268, 8, 9, "#2c211c")
        for side in (-1, 1):
            for k in (-1, 0, 1):
                d.line(((hx + side * 34) * s, (314 + k * 5) * s, (hx + side * 100) * s, (314 + k * 16) * s), fill="#f1e4d0", width=2 * s)
        d.rounded_rectangle(((cx - 82) * s, 352 * s, (cx + 82) * s, 398 * s), 22 * s, fill=scarf)
        d.rounded_rectangle(((cx + 22) * s, 372 * s, (cx + 60) * s, 470 * s), 12 * s, fill=scarf)
    e(249, 122, 17, 17, "#b5474f")
    e(275, 122, 17, 17, "#b5474f")
    d.polygon([(234 * s, 130 * s), (290 * s, 130 * s), (262 * s, 163 * s)], fill="#b5474f")
    im.resize((520, 620), Image.LANCZOS).save(OUT / "otters.png")


def skyline():
    w, h = 1000, 700
    im = Image.new("RGB", (w, h), "#e9dccb")
    d = ImageDraw.Draw(im)
    ink = "#4b4a50"
    x = 90
    while x < 910:
        bw = random.randint(24, 58)
        bh = random.randint(50, 170) if abs(x - 540) > 60 else random.randint(40, 80)
        d.rectangle((x, 540 - bh, x + bw, 540), fill=random.choice([ink, "#6b6970", "#85828a"]))
        x += bw + random.randint(0, 5)
    d.polygon([(531, 540), (549, 540), (543, 250), (537, 250)], fill=ink)
    d.ellipse((518, 236, 562, 262), fill=ink)
    d.polygon([(537, 238), (543, 238), (540, 110)], fill=ink)
    d.pieslice((330, 480, 460, 600), 180, 360, fill="#85828a")
    d.rectangle((90, 540, 910, 545), fill=ink)
    im.save(OUT / "skyline.png")


for draw in (monitor, notebook, otters, skyline):
    draw()
