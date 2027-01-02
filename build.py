#!/usr/bin/env python3
"""Refresh the marked notes and questions sections from the Markdown sources."""
from pathlib import Path
from html import escape
import re
from datetime import datetime, timezone
from email.utils import format_datetime
ROOT = Path(__file__).resolve().parent
SITE = "https://draghiciu75-svg.github.io/what-remains-sacred/"
NAME = "What Remains Sacred"
DESC = "Short notes on meaning and ordinary life."
START = "<!-- CONTENT:START -->"
END = "<!-- CONTENT:END -->"

def blocks(path):
    for part in re.split(r"(?m)^---\s*$", path.read_text(encoding="utf-8").strip()):
        lines = part.strip().splitlines()
        meta = {}
        while lines and re.match(r"^(date|title|question):", lines[0]):
            k, val = lines.pop(0).split(":", 1)
            meta[k] = val.strip()
        body = "\n".join(lines).strip()
        match = re.search(r"\nQuestion:\s*(.+)$", body, re.DOTALL)
        if match:
            meta["followup"] = match.group(1).strip()
            body = body[:match.start()].strip()
        if meta.get("title") or body:
            yield meta, body

def iso(text):
    try:
        return datetime.strptime(text, "%d %B %Y").replace(tzinfo=timezone.utc)
    except ValueError:
        return None

def render(path, kind):
    result = []
    for meta, body in blocks(path):
        title = meta.get("title", "")
        question = meta.get("question", "")
        followup = meta.get("followup", "")
        if kind == "note":
            question = followup or question
        paras = "\n".join("<p>" + escape(p.strip()) + "</p>" for p in body.split("\n\n") if p.strip())
        q = ('<p class="question">' + escape(question) + '</p>') if question and (kind == "note" or question != title) else ""
        if kind == "note":
            paras = paras + q
        else:
            paras = q + paras + ("\n<p>" + escape(followup) + "</p>" if followup else "")
        day = iso(meta.get("date", ""))
        anchor = f' id="n-{day:%Y-%m-%d}"' if day and kind == "note" else ""
        result.append(f'<article class="{kind}"{anchor}><div class="{kind}-date">{escape(meta.get("date", ""))}</div><h2>{escape(title)}</h2>{paras}</article>')
    return "\n\n".join(result) or '<p class="empty">No entries published yet.</p>'

for page, source, kind in [("daily.html", "thoughts.md", "note"), ("questions.html", "questions.md", "qa")]:
    path = ROOT / page
    html = path.read_text(encoding="utf-8")
    if START not in html or END not in html:
        raise SystemExit(f"Missing content markers in {page}; refusing to overwrite the page.")
    before, remaining = html.split(START, 1)
    _, after = remaining.split(END, 1)
    updated = before + START + "\n" + render(ROOT / source, kind) + "\n" + END + after
    path.write_text(updated, encoding="utf-8")
    print(f"Updated {page}")

def latest_and_feed():
    entries = list(blocks(ROOT / "thoughts.md"))
    dated = sorted([(iso(m.get("date", "")), m, b) for m, b in entries if iso(m.get("date", ""))], key=lambda x: x[0], reverse=True)
    if not dated:
        return
    day, meta, body = dated[0]
    first = body.split("\n\n")[0].strip()
    block = (f'<p class="latest-label">Latest note · {escape(meta["date"])}</p>'
             f'<h2><a href="daily.html#n-{day:%Y-%m-%d}">{escape(meta.get("title", ""), quote=False)}</a></h2>'
             f'<p>{escape(first, quote=False)}</p>')
    path = ROOT / "index.html"
    html = path.read_text(encoding="utf-8")
    before, remaining = html.split("<!-- LATEST:START -->", 1)
    _, after = remaining.split("<!-- LATEST:END -->", 1)
    path.write_text(before + "<!-- LATEST:START -->\n" + block + "\n<!-- LATEST:END -->" + after, encoding="utf-8")
    items = "".join(
        f"<item><title>{escape(m.get('title', ''))}</title><link>{SITE}daily.html#n-{d:%Y-%m-%d}</link>"
        f"<guid>{SITE}daily.html#n-{d:%Y-%m-%d}</guid><pubDate>{format_datetime(d)}</pubDate>"
        f"<description>{escape(b)}</description></item>\n" for d, m, b in dated)
    (ROOT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n'
        f"<title>{NAME}</title><link>{SITE}</link><description>{DESC}</description>\n{items}</channel></rss>\n", encoding="utf-8")
    print("Updated index.html and feed.xml")

latest_and_feed()
