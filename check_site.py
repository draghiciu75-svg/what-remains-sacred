#!/usr/bin/env python3
"""Check local page links, asset references, fragments and sitemap entries."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET
import re

ROOT = Path(__file__).resolve().parent
PROJECT = "what-remains-sacred"
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.duplicates = []
        self.refs = []
        self.headings = 0
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        ident = values.get("id")
        if ident:
            if ident in self.ids:
                self.duplicates.append(ident)
            self.ids.add(ident)
        if tag == "h1":
            self.headings += 1
        for key in ("href", "src", "poster"):
            if values.get(key):
                self.refs.append(values[key])

pages = {}
errors = []
for path in sorted(ROOT.glob("*.html")):
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    pages[path.name] = page
    if page.duplicates:
        errors.append(f"{path.name}: duplicate IDs: {page.duplicates}")
    if page.headings != 1:
        errors.append(f"{path.name}: expected one h1; found {page.headings}")

def resolve(source, ref):
    u = urlsplit(ref)
    if u.scheme or u.netloc:
        return
    path = unquote(u.path)
    fragment = unquote(u.fragment)
    absolute = path.startswith("/")
    if absolute:
        parts = path.split("/", 2)
        if len(parts) < 3 or parts[1] != PROJECT:
            errors.append(f"{source}: unexpected absolute path: {ref}")
            return
        path = parts[2]
    path = path or ("index.html" if absolute else source)
    target = ROOT / path if absolute or not u.path else ROOT / Path(source).parent / path
    if target.is_dir():
        target = target / "index.html"
    if not target.is_file():
        errors.append(f"{source}: missing target: {ref}")
    elif fragment and target.suffix == ".html":
        parsed = pages.get(target.name)
        if parsed and fragment not in parsed.ids:
            errors.append(f"{source}: missing fragment: {ref}")

for source, page in pages.items():
    for ref in page.refs:
        resolve(source, ref)
    html = (ROOT / source).read_text(encoding="utf-8")
    for match in re.finditer(r"""url\(["']?([^"')]+)["']?\)""", html):
        resolve(source, match.group(1).strip())
for css in ROOT.rglob("*.css"):
    for match in re.finditer(r"""url\(["']?([^"')]+)["']?\)""", css.read_text(encoding="utf-8")):
        resolve(str(css.relative_to(ROOT)), match.group(1).strip())
for source in ("daily.html", "questions.html"):
    html = (ROOT / source).read_text(encoding="utf-8")
    for marker in ("<!-- CONTENT:START -->", "<!-- CONTENT:END -->"):
        if html.count(marker) != 1:
            errors.append(f"{source}: missing or duplicate content marker {marker}")

sitemap = ROOT / "sitemap.xml"
urls = [e.text for e in ET.parse(sitemap).findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
if len(urls) != len(set(urls)):
    errors.append("sitemap.xml: duplicate URLs")
for url in urls:
    if url:
        resolve("sitemap.xml", urlsplit(url).path)
if errors:
    raise SystemExit("\n".join(errors))
print(f"Passed: {len(pages)} HTML pages, local links, assets, anchors, content markers and sitemap.")
