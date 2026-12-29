"""Build each direction into one self-contained HTML file.

Usage: python3 design/directions/build.py
Tokens in src/*.html: {{fonts}}, {{vcard}}, {{file:NAME}} (from src/).
"""
from pathlib import Path
import re

from shared import PREVIEW, VCARD_URI

HERE = Path(__file__).parent
for page in sorted((HERE / "src").glob("*.html")):
    html = page.read_text()
    html = html.replace("{{fonts}}", (HERE / "fonts" / f"{page.stem}.css").read_text())
    html = html.replace("{{vcard}}", VCARD_URI)
    html = re.sub(r"\{\{file:([\w.-]+)\}\}", lambda m: (HERE / "src" / m[1]).read_text(), html)
    html = html.replace('<a href="https://', '<a target="_blank" rel="noopener" href="https://')
    # Shared previews run in a frame that blocks downloads and email links, so say so there.
    html = html.replace("</body>", PREVIEW + "</body>")
    out = HERE / page.name
    out.write_text(html)
    print(f"{out.name}: {len(html) // 1024} KB")
