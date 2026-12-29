"""Builds the page, the PDF resume and the contact card from content/resume.yaml into site/dist/.

The room's pictures are squeezed into AVIF on the way. That takes about half a minute the first
time. After that they come from site/.cache/, which is safe to delete.

uv run site/build.py [--resume FILE] [--out DIR]
"""

import argparse
import hashlib
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FRAMES = [ROOT / "design" / "inspection" / "frames", ROOT / "room" / "frames"]  # the room, then what changed since
CACHE = HERE / ".cache"
AVIF = {"quality": 55, "speed": 6, "subsampling": "4:2:0", "max_threads": 1}  # looks the same as the original
SHARE = (325, 160, 1760, 913)  # the part of the opening that shows up when the link is shared
FACE = (1085, 200, 1510, 625)  # the robot's face, for the Home Screen
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def months(job, now="now"):
    """2026-04 to present becomes Apr 2026 to now."""

    def split(date):
        year, month = date.split("-")
        return MONTHS[int(month) - 1], year

    month, year = split(job["start"])
    if job["end"] == "present":
        return f"{month} {year} to {now}"
    last_month, last_year = split(job["end"])
    first = month if year == last_year else f"{month} {year}"
    return f"{first} to {last_month} {last_year}"


def years(item):
    return f"{str(item['start'])[:4]} to {str(item['end'])[:4]}"


def place(item):
    """The name and its city, or its country when there is no city. Air Mauritius says it already."""
    if "shown_as" in item:
        return item["shown_as"]
    name, where = item.get("company") or item["school"], item["location"].split(",")[0]
    return name if where in name else f"{name}, {where}"


def city(location):
    """Toronto, Ontario, Canada becomes Toronto, Ontario."""
    return ", ".join(location.split(", ")[:2])


def bare(url):
    return url.removeprefix("https://").removeprefix("www.")


def curl(value):
    """Straight apostrophes are easier to type, curly ones are right on the page."""
    return value.replace("'", "\u2019") if isinstance(value, str) else value


def render(template, facts):
    env = Environment(
        loader=FileSystemLoader(HERE),
        autoescape=True,
        undefined=StrictUndefined,
        finalize=curl,
        keep_trailing_newline=True,
    )
    env.filters.update(months=months, years=years, place=place, city=city, bare=bare)
    jobs = [{"display": "", **job} for job in facts["experience"]]
    return env.get_template(template).render({**facts, "experience": jobs, "files": names(facts)})


def names(facts):
    name = facts["basics"]["name"].replace(" ", "-")
    return {"pdf": f"{name}-Resume.pdf", "card": f"{name}.vcf"}


def pdf(facts):
    """Chrome prints resume.html. The fonts are inside print.css, so nothing else is loaded."""
    fonts = f"<style>{(HERE / 'fonts' / 'print.css').read_text()}</style>"
    text = render("resume.html", facts).replace('<link rel="stylesheet" href="fonts/print.css">', fonts)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page()
        tab.set_content(text)
        tab.evaluate("document.fonts.ready")
        made = tab.pdf(prefer_css_page_size=True, print_background=True, tagged=True)
        browser.close()
    pages = len(re.findall(rb"/Type\s*/Page\b", made))
    if pages != 1:
        raise SystemExit(f"The PDF came out at {pages} pages instead of one, so nothing was built.")
    return made


def card(facts):
    """vCard 3.0, which iPhone, Android and Outlook all read."""

    def safe(value):
        return re.sub(r"([\\,;])", r"\\\1", value)

    basics, links = facts["basics"], facts["links"]
    first, last = basics["name"].rsplit(" ", 1)
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{safe(last)};{safe(first)};;;",
        f"FN:{safe(basics['name'])}",
        f"TITLE:{safe(facts['experience'][0]['title'])}",
        f"EMAIL;TYPE=INTERNET:{basics['email']}",
        f"item1.URL:{links['website']}",
        "item1.X-ABLabel:Website",
        f"item2.URL:{links['linkedin']}",
        "item2.X-ABLabel:LinkedIn",
        "END:VCARD",
    ]
    return "".join(f"{line}\r\n" for line in lines).encode()


def squeeze(picture):
    """The picture as AVIF, from the cache when it was done before."""
    source = picture.read_bytes()
    done = CACHE / f"{hashlib.sha256(source + repr(AVIF).encode()).hexdigest()}.avif"
    if not done.exists():
        CACHE.mkdir(exist_ok=True)
        half = done.with_suffix(f".{os.getpid()}")
        Image.open(picture).convert("RGB").save(half, "AVIF", **AVIF)
        half.replace(done)
    return done


def pictures(html, out):
    """The room, the share preview and the Home Screen icon. The page's own stills also stay as WebP, for old browsers."""
    room = {f.relative_to(frames): f for frames in FRAMES for f in frames.rglob("*") if f.is_file()}
    webp = [name for name in room if name.suffix == ".webp"]
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
        small = dict(zip(webp, pool.map(squeeze, [room[name] for name in webp]), strict=True))
    for name, source in room.items():
        target = out / "frames" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name in small:
            shutil.copyfile(small[name], target.with_suffix(".avif"))
        if name not in small or f"frames/{name}" in html:
            shutil.copyfile(source, target)
    share = Image.open(room[Path("wide/000.webp")]).convert("RGB").crop(SHARE)
    share.resize((1200, 630), Image.Resampling.LANCZOS).save(out / "share.jpg", quality=88, progressive=True)
    face = Image.open(room[Path("wide/062.webp")]).convert("RGB").crop(FACE)
    face.resize((192, 192), Image.Resampling.LANCZOS).save(out / "icon.png", optimize=True)


def build(resume, out):
    facts = yaml.safe_load(resume.read_text())
    for job in facts["experience"]:
        if not job["points"]:
            raise SystemExit(f"{job['id']} has no confirmed points, so the page was not built.")
    if out.exists() and any(out.iterdir()) and not (out / "scene.js").exists():
        raise SystemExit(f"{out} holds something else, so it was left alone.")
    html, resume_pdf, files = render("page.html", facts), pdf(facts), names(facts)
    # Only swap in the new page once everything has built without errors.
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / "index.html").write_text(html)
    (out / files["pdf"]).write_bytes(resume_pdf)
    (out / files["card"]).write_bytes(card(facts))
    for name in ("style.css", "scene.js", "icon.svg"):
        shutil.copy2(HERE / name, out)
    shutil.copytree(HERE / "fonts", out / "fonts", ignore=shutil.ignore_patterns("print.css"))
    pictures(html, out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume", type=Path, default=ROOT / "content" / "resume.yaml")
    ap.add_argument("--out", type=Path, default=HERE / "dist")
    args = ap.parse_args()
    build(args.resume, args.out)
    for name in ("tall", "wide"):
        files = [f for f in (args.out / "frames" / name).iterdir() if f.suffix != ".webp"]
        print(f"{name}: {sum(f.stat().st_size for f in files) / 1e6:.2f} MB of pictures and movement")
    print(f"Built {args.out}")
