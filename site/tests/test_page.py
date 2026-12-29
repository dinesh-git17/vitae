"""Checks the built page, PDF and contact card against the resume file, and the page in a real browser.

uv run pytest site/tests
"""

import functools
import html
import http.server
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import yaml
from PIL import Image
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
RESUME = ROOT / "content" / "resume.yaml"
SOURCE = ROOT / "private" / "resume-source.yaml"  # raw notes, only on Din's Mac
FACTS = yaml.safe_load(RESUME.read_text())
SIZES = {
    "desktop": (1440, 860, False),
    "short laptop": (1280, 640, False),
    "tablet": (820, 1180, True),
    "phone": (402, 714, True),
    "small phone": (375, 600, True),
    "sideways phone": (874, 402, True),
    "sideways iPhone": (750, 320, True),
}


def run(out, resume=RESUME):
    return subprocess.run(
        [sys.executable, ROOT / "site" / "build.py", "--resume", resume, "--out", out],
        capture_output=True,
        text=True,
        check=False,
    )


def text_of(out):
    page = (out / "index.html").read_text()
    words = html.unescape(re.sub(r"<[^>]+>", " ", page[page.index("<body>") :]))
    return " ".join(words.replace("\u2019", "'").split())


def private_words():
    """Source notes and unconfirmed text that visitors must never see."""
    private = [FACTS["links"]["portfolio"], "Stealth", "GPA", "Kappa Sigma"]
    return private + (source_notes() if SOURCE.exists() else [])


def source_notes():
    facts = yaml.safe_load(SOURCE.read_text())
    notes = [facts["basics"]["linkedin_text"]["about"], facts["basics"]["linkedin_text"]["headline"]]
    notes += facts["links"]["notes"]
    for job in facts["experience"]:
        notes += [*job["linkedin_text"], *job.get("check", []), *job.get("notes", [])]
    return notes + [item["name"] for item in facts["certifications"]]


def pdf_text(out):
    text = PdfReader(out / "Dinesh-Dawonauth-Resume.pdf").pages[0].extract_text()
    return " ".join(text.replace("\u2019", "'").split())


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("page")
    result = run(out)
    assert result.returncode == 0, result.stderr
    return out


@pytest.fixture(scope="session")
def address(built):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=built))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        yield browser
        browser.close()


def test_every_confirmed_fact_is_on_the_page(built):
    facts, text = yaml.safe_load(RESUME.read_text()), text_of(built)
    wanted = [facts["basics"]["name"], facts["basics"]["headline"]]
    wanted += [part for step in facts["story"].values() if isinstance(step, dict) for part in step.values()]
    wanted += [part for job in facts["experience"] for part in (job["title"], *job["points"])]
    wanted += [item for skill in facts["skills"] for item in (skill["area"], *skill["items"])]
    wanted += [facts["education"][0]["degree"], *(language["name"] for language in facts["languages"])]
    assert [w for w in wanted if " ".join(w.split()) not in text] == []


def test_source_notes_stay_off_the_page(built):
    page = (built / "index.html").read_text().replace("\u2019", "'")
    assert [p for p in private_words() if html.escape(p, quote=False) in page or p in page] == []


@pytest.mark.skipif(not SOURCE.exists(), reason="the raw notes are only on Din's Mac")
def test_source_notes_stay_out_of_the_public_file():
    words = " ".join(RESUME.read_text().split())
    assert [note for note in source_notes() if " ".join(note.split()) in words] == []


def test_search_engines_may_list_the_page(built):
    assert "noindex" not in (built / "index.html").read_text()


def test_pdf_is_one_tagged_page_in_reading_order(built):
    facts, pdf = yaml.safe_load(RESUME.read_text()), PdfReader(built / "Dinesh-Dawonauth-Resume.pdf")
    assert len(pdf.pages) == 1
    assert [float(side) for side in pdf.pages[0].mediabox[2:]] == [612, 792]  # Letter
    assert pdf.trailer["/Root"]["/MarkInfo"]["/Marked"]
    fonts = [font.get_object() for font in pdf.pages[0]["/Resources"]["/Font"].values()]
    assert {font["/Subtype"] for font in fonts} == {"/Type0"}  # real fonts, not drawings of letters
    wanted = [facts["basics"]["name"], facts["basics"]["headline"], facts["basics"]["email"], "Work experience"]
    for job in facts["experience"]:
        wanted += [job["title"], job.get("shown_as", job["company"]), job["start"][:4], *job["points"]]
    wanted += ["Education", facts["education"][0]["degree"], "Skills"]
    wanted += [f"{skill['area']}: {', '.join(skill['items'])}" for skill in facts["skills"]]
    text, place = pdf_text(built), 0
    for words in wanted:
        found = text.find(" ".join(words.split()), place)
        assert found >= 0, f"missing or out of order: {words}"
        place = found + len(words)
    assert [p for p in private_words() if p in text] == []


def test_contact_card(built):
    card = (built / "Dinesh-Dawonauth.vcf").read_bytes().decode()
    assert card.endswith("END:VCARD\r\n") and card.count("\n") == card.count("\r\n")
    assert card.split("\r\n")[:-1] == [
        "BEGIN:VCARD",
        "VERSION:3.0",
        "N:Dawonauth;Dinesh;;;",
        "FN:Dinesh Dawonauth",
        "TITLE:Machine Learning Engineer",
        "EMAIL;TYPE=INTERNET:din@dins.dev",
        "item1.URL:https://dineshd.cv",
        "item1.X-ABLabel:Website",
        "item2.URL:https://www.linkedin.com/in/dineshsdawonauth",
        "item2.X-ABLabel:LinkedIn",
        "END:VCARD",
    ]


def test_share_preview_and_icons(built):
    page = (built / "index.html").read_text()
    basics, site = FACTS["basics"], FACTS["links"]["website"]
    found = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):[^"]+)" content="([^"]+)"', page))
    title = html.unescape(re.search("<title>(.*?)</title>", page)[1])
    assert html.unescape(found["og:title"]) == title == f"{basics['name']}, {FACTS['experience'][0]['title'].lower()}"
    assert basics["headline"].replace("'", "\u2019") in html.unescape(found["og:description"])
    assert found["og:url"] == f"{site}/" and f'<link rel="canonical" href="{site}/">' in page
    assert found["og:image"] == f"{site}/share.jpg"  # other sites need the whole address
    assert found["twitter:card"] == "summary_large_image"
    with Image.open(built / "share.jpg") as share:
        assert share.size == (int(found["og:image:width"]), int(found["og:image:height"])) == (1200, 630)
    assert (built / "share.jpg").stat().st_size < 300_000
    with Image.open(built / "icon.png") as icon:
        assert icon.size == (192, 192)
    assert (built / "icon.svg").exists()


@pytest.mark.parametrize("name", ["phone", "desktop"])
def test_download_is_small(browser, address, name):
    """Counts what a visitor really downloads for the whole scene. The phone limit is in docs/PRD.md."""
    size, limit = {"phone": ((390, 664), 7e6), "desktop": ((1440, 860), 9e6)}[name]
    page = browser.new_page(viewport={"width": size[0], "height": size[1]})
    got = {}
    page.on("response", lambda r: got.update({r.url: int(r.headers.get("content-length", 0))}))
    page.goto(address, wait_until="networkidle")
    page.close()
    pictures = [url for url in got if url.endswith(".avif")]
    assert len(pictures) == 167 and not [url for url in got if url.endswith(".webp")]
    assert sum(got.values()) < limit, f"{sum(got.values()) / 1e6:.2f} MB"


def test_a_second_pdf_page_stops_the_build(tmp_path):
    copy = tmp_path / "resume.yaml"
    line = "      - Built the dashboards executives used to follow the business.\n"
    assert RESUME.read_text().count(line) == 1
    copy.write_text(RESUME.read_text().replace(line, line * 12))
    result = run(tmp_path / "out", copy)
    assert result.returncode != 0 and "2 pages" in result.stderr
    assert not (tmp_path / "out").exists()


def test_changing_a_fact_changes_everything(tmp_path):
    copy = tmp_path / "resume.yaml"
    words = RESUME.read_text()
    changes = {
        "title: Data Scientist\n": ("title: Data Wrangler\n", "Data Wrangler"),
        "end: 2026-03": ("end: 2026-02", "Apr 2024 to Feb 2026"),
        "email: din@dins.dev": ("email: new@example.com", None),
        "heading: So it goes back.": ("heading: Back it goes.", "Back it goes."),
        "[PySpark, Snowflake, dbt]": ("[PySpark, <Snow & Co>]", "PySpark, <Snow & Co>"),
    }
    for old, (new, _) in changes.items():
        assert words.count(old) == 1, old
        words = words.replace(old, new)
    copy.write_text(words)
    result = run(tmp_path / "out", copy)
    assert result.returncode == 0, result.stderr
    text = text_of(tmp_path / "out")
    assert [shown for _, shown in changes.values() if shown and shown not in text] == []
    assert (tmp_path / "out" / "index.html").read_text().count("mailto:new@example.com") == 2
    text = pdf_text(tmp_path / "out")
    assert [w for w in ("Data Wrangler", "Apr 2024 to Feb 2026", "new@example.com") if w not in text] == []
    assert "EMAIL;TYPE=INTERNET:new@example.com\r\n" in (tmp_path / "out" / "Dinesh-Dawonauth.vcf").read_text(
        newline=""
    )


def test_unconfirmed_jobs_stop_the_build(tmp_path):
    copy = tmp_path / "resume.yaml"
    copy.write_text(
        RESUME.read_text().replace(
            "    points:\n      - Handled daily cash flow, reconciliations and currency conversions.\n",
            "    points: []\n",
        )
    )
    result = run(tmp_path / "out", copy)
    assert result.returncode != 0 and "air-mauritius" in result.stderr
    assert not (tmp_path / "out").exists()


def test_other_folders_are_left_alone(tmp_path):
    (tmp_path / "keep.txt").write_text("mine")
    assert run(tmp_path).returncode != 0
    assert (tmp_path / "keep.txt").read_text() == "mine"


@pytest.mark.parametrize("size", SIZES)
def test_scrolls_cleanly(browser, address, size):
    width, height, touch = SIZES[size]
    context = browser.new_context(viewport={"width": width, "height": height}, has_touch=touch, is_mobile=touch)
    page, problems = context.new_page(), []
    page.on("console", lambda m: problems.append(m.text) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("response", lambda r: problems.append(r.url) if not r.ok else None)
    page.goto(address, wait_until="networkidle")
    assert page.evaluate("document.documentElement.classList.contains('live')")
    for step in range(1, 9):
        page.evaluate("part => scrollTo(0, part * document.documentElement.scrollHeight)", step / 8)
        page.wait_for_timeout(150)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    context.close()
    assert problems == []


def test_keyboard_and_links(browser, address):
    page = browser.new_page(viewport={"width": 1440, "height": 860})
    page.goto(address, wait_until="networkidle")
    below = ["Resume as a one-page PDF", "Email me", "Save my contact", "Resume (PDF)", "LinkedIn", "GitHub"]
    order = []
    for _ in range(10):
        page.keyboard.press("Tab")
        order.append(page.evaluate("document.activeElement.innerText"))
    assert order == ["Story", "Work", "Skills", "Email me", *below]
    for name, target in {"Work": "#work-title", "Skills": "#skills", "Story": ".step.wall h2"}.items():
        page.get_by_role("link", name=name, exact=True).focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        spot = page.locator(target)
        assert 60 < spot.bounding_box()["y"] < 500, name  # on screen, and clear of the bar
        assert page.locator(".bar [aria-current]").inner_text() == name
    assert page.locator(".step.wall").evaluate("e => getComputedStyle(e).opacity") == "1"
    for name, kind in {"Resume (PDF)": "application/pdf", "Save my contact": "vcard"}.items():
        file = page.request.get(address + page.get_by_role("link", name=name).get_attribute("href"))
        assert file.ok and kind in file.headers["content-type"], name
    page.close()


def test_words_hold_still_while_the_room_moves(browser, address):
    """One notch of the wheel moves the page the usual distance, and nothing jumps."""
    page = browser.new_page(viewport={"width": 1440, "height": 860})
    page.goto(address, wait_until="networkidle")
    page.evaluate("scrollTo(0, 6 * innerHeight)")
    page.wait_for_timeout(1500)
    words, top = page.locator(".step").nth(3), "e => [e.getBoundingClientRect().top, getComputedStyle(e).opacity]"
    before, start = words.evaluate(top), page.evaluate("scrollY")
    page.mouse.move(700, 400)
    for _ in range(4):
        page.mouse.wheel(0, 100)
        page.wait_for_timeout(60)
    assert words.evaluate(top) == before and before[1] == "1"
    page.wait_for_timeout(1200)
    assert page.evaluate("scrollY") == start + 400
    # Never two blocks of words at once.
    for place in range(0, 115, 5):
        page.evaluate("at => scrollTo(0, at * innerHeight)", place / 10)
        page.wait_for_timeout(120)
        shown = page.evaluate("[...document.querySelectorAll('.step')].filter(e => +e.style.opacity > .02).length")
        assert shown <= 1, place / 10
    page.close()


def test_room_runs_behind_an_iphones_bars(browser, address):
    """Safari 27 shows the strips behind its bars only while the sticky scene has no colour of its own."""
    agent = (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) {}Safari/604.1"
    )
    colour = "e => [getComputedStyle(e).backgroundColor, getComputedStyle(e, '::after').display]"
    for version, behind in {
        "Version/27.0 Mobile/15E148 ": True,
        "Version/26.0 Mobile/15E148 ": False,
        "": False,
    }.items():
        context = browser.new_context(
            viewport={"width": 402, "height": 714}, has_touch=True, is_mobile=True, user_agent=agent.format(version)
        )
        page, problems = context.new_page(), []
        page.on("console", lambda m, found=problems: found.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e, found=problems: found.append(str(e)))
        page.goto(address, wait_until="networkidle")
        strips = page.locator(".edge")
        assert strips.count() == (2 if behind else 0), version
        assert (page.locator(".stage").evaluate(colour) == ["rgba(0, 0, 0, 0)", "none"]) == behind, version
        for place in (0, 5950, 6250):
            page.evaluate("y => scrollTo(0, y)", place)
            page.wait_for_timeout(1200)
            assert abs(page.locator(".stage").bounding_box()["y"]) < 1.5, (version, place)
            if place:  # the same words, before and after a swipe
                words = page.locator(".step").nth(3)
                box = words.bounding_box()
                assert words.evaluate("e => getComputedStyle(e).opacity") == "1"
                assert abs(box["y"] + box["height"] - (714 - 2.6 * 16)) < 1.5, (version, place)
            if behind:
                top, low = strips.nth(0).bounding_box(), strips.nth(1).bounding_box()
                assert abs(top["y"] + 62) < 1.5 and top["y"] + top["height"] > 0
                assert low["y"] < 714 and low["y"] + low["height"] > 714 + 50
                drawn = "e => e.toDataURL().length > 5000"
                assert strips.nth(0).evaluate(drawn) and strips.nth(1).evaluate(drawn)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        context.close()
        assert problems == [], version


@pytest.mark.parametrize(
    "options", [{"reduced_motion": "reduce"}, {"java_script_enabled": False}], ids=["calm", "no script"]
)
def test_still_version_shows_everything(browser, address, options):
    context = browser.new_context(viewport={"width": 402, "height": 714}, **options)
    page = context.new_page()
    page.goto(address)
    for heading in yaml.safe_load(RESUME.read_text())["story"].values():
        if isinstance(heading, dict):
            words = page.get_by_role("heading", name=heading["heading"].replace("'", "\u2019"))
            words.scroll_into_view_if_needed()
            assert words.is_visible()
    context.close()
