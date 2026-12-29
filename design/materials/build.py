"""Build the three material studies. Usage: python3 design/materials/build.py (after fields.py)"""
import base64
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "directions"))
from shared import PREVIEW, VCARD_URI  # noqa: E402

GOLD = [[7, "rgba(20,8,30,.42)", 1.5, 3], [5, "#9a6414", 0, 0], [3.6, "#d9a437", 0, -.4], [1.3, "#fff0b8", -.4, -1.2]]
SUN = [[58, "rgba(255,206,120,.14)", 0, 0], [40, "rgba(255,212,130,.22)", 0, 0], [24, "rgba(255,222,150,.32)", 0, 0], [11, "rgba(255,236,190,.42)", 0, 0]]
LOOKS = {
    "silk": dict(ground=[.125, .19, .11], tight=.012, title="Silk and brass", font="400 $px 'Tenor Sans'", track=-.03, cap=.72, lead=.94, nudge=.05, ink=[.965, .87, .82],
        wide=[.5, .5, 1], phone=[.6, .5, 1], start=[.62, .52], startPhone=[.62, .5], keep=0, ms=1, pen=[],
        name2=dict(lines=["Dinesh", "Dawonauth"], w=.385, top=122), namePhone=dict(lines=["Dinesh", "Dawonauth"], w=1, bottom=194),
        css="""body { background: #33472f; color: #f8e3d9; font: 460 1.0625rem/1.5 "Public Sans", system-ui, sans-serif; }
.say { top: calc(var(--under) + 2.6rem); max-width: 19rem; } .say p { font-size: clamp(1.15rem, 1.5vw, 1.5rem); line-height: 1.3; }
.btn { background: #e8553f; color: #1d0805; border-radius: 2rem; }
@media (max-width: 760px) { .say { top: auto; bottom: var(--space); max-width: none; } }"""),
    "wind": dict(ground=[.02, .055, .035], tight=.03, title="Wind field", font="400 $px Jost", track=-.045, cap=.72, lead=.9, nudge=.05, ink=[.97, .94, .84],
        wide=[.5, .5, 1], phone=[.62, .5, 1], start=[.70, .16], startPhone=[.62, .2], keep=4, ms=2600, pen=SUN,
        name2=dict(lines=["Dinesh", "Dawonauth"], w=.6, top=122), namePhone=dict(lines=["Dinesh", "Dawonauth"], w=1, bottom=194),
        css="""body { background: #0b1a14; color: #fbf4dd; font: 480 1.0625rem/1.5 "Instrument Sans", system-ui, sans-serif; }
#line { mix-blend-mode: overlay; }
.say { left: 0; right: 0; bottom: 0; padding: 7rem var(--space) var(--space); display: flex; justify-content: space-between; align-items: end; gap: 2rem; background: linear-gradient(transparent, rgba(5,14,9,.82) 78%); }
.say p { margin: 0; font-size: clamp(1.25rem, 1.9vw, 1.9rem); line-height: 1.25; max-width: 24ch; }
.btn { background: #f6cf7c; color: #1a1405; border-radius: .4rem; }
@media (max-width: 760px) { .say { display: block; background: none; padding-top: 0; } .say p { margin-bottom: 1.1rem; } }"""),
    "ink": dict(ground=[.075, .055, .27], tight=.012, title="Ink on water", font="400 $px Anton", track=-.012, cap=.86, lead=.98, nudge=.02, ink=[.975, .925, .85],
        wide=[.5, .5, 1], phone=[.66, .5, 1], start=[.3, .33], startPhone=[.7, .2], keep=5, ms=3200, pen=GOLD,
        name2=dict(lines=["Dinesh", "Dawonauth"], w=.36, bottom=216), namePhone=dict(lines=["Dinesh", "Dawonauth"], w=1, bottom=196),
        css="""body { background: #17124a; color: #fbeedd; font: 480 1.0625rem/1.5 "Public Sans", system-ui, sans-serif; }
nav { inset: auto auto var(--space) calc(var(--space) + 13.2rem); min-height: 3.4rem; align-items: center; }
.say { bottom: var(--space); max-width: 24rem; } .say p { font-size: clamp(1.1rem, 1.35vw, 1.35rem); line-height: 1.32; margin-bottom: 1.1rem; }
.btn { background: #fbeedd; color: #17124a; border-radius: .3rem; }
@media (max-width: 760px) { nav { inset: var(--space) var(--space) auto; min-height: 0; } .say { max-width: none; } }"""),
}


def data(path, kind):
    return f"data:image/{kind};base64," + base64.b64encode(path.read_bytes()).decode()


page, live = (HERE / "src/page.html").read_text(), (HERE / "src/live.js").read_text()
for name, look in LOOKS.items():
    look = dict(look, name=name, art=data(HERE / "art" / f"{name}.webp", "webp"), field=data(HERE / "src" / f"{name}.field.png", "png"))
    html = page
    for key, value in {"title": look["title"], "fonts": (HERE / "fonts" / f"{name}.css").read_text(), "css": look.pop("css"),
                       "vcard": VCARD_URI, "look": json.dumps(look), "live": live}.items():
        html = html.replace("{{" + key + "}}", value)
    (HERE / f"{name}.html").write_text(html.replace("</body>", PREVIEW + "</body>"))
    print(f"{name}.html: {len(html) // 1024} KB")
